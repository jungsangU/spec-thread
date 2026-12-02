import json
import os
import sys
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory
import subprocess
import unittest
from unittest.mock import patch
from uuid import UUID

from sdd_core.setup import setup, SETUP
from sdd_core.version_sync import PROJECT, RUNNER, install_skills, runner_bytes
from sdd_core.baseline import ensure_project_id, scaffold, validate


class SetupTest(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.state = None
        self.calls = []
        self.addCleanup(patch.stopall)
        patch('sdd_core.setup.version', return_value='1.4.0').start()
        patch('sdd_core.setup.official_state', side_effect=lambda root: self.state).start()
        patch('sdd_core.setup.official', side_effect=self.official).start()

    def official(self, root, *args, **kwargs):
        self.calls.append(args)
        (root / '.specify').mkdir(exist_ok=True)
        self.state = {'status': 'ok', 'installed_integrations': ['codex'],
                      'missing_managed_files': 0, 'modified_managed_files': 0}
        return ''

    def run_setup(self, action='install', **kwargs):
        return setup(self.root, action, 'codex', yes=True, emit=lambda value: None, **kwargs)

    def test_bootstrap_can_defer_completion_without_suppressing_stage_progress(self):
        messages = []
        result = setup(self.root, 'install', 'codex', yes=True, emit=messages.append, announce_completion=False)
        self.assertEqual(result['status'], 'complete')
        self.assertTrue(any('3/3' in message for message in messages))
        self.assertFalse(any('완료했습니다' in message or '$sdd-init' in message for message in messages))

    def test_scaffold_preserves_project_identity(self):
        from sdd_core.records import read_document

        (self.root / '.specify').mkdir()
        scaffold(self.root)
        identity = read_document(self.root, 'features.yaml')['project_id']
        self.assertEqual(UUID(identity).version, 4)
        scaffold(self.root)
        self.assertEqual(read_document(self.root, 'features.yaml')['project_id'], identity)

        clone = self.root / 'renamed-clone'
        copytree(self.root / '.specify', clone / '.specify')
        self.assertEqual(ensure_project_id(clone), identity)
        self.assertNotEqual(ensure_project_id(clone, fork_from=identity), identity)
        self.assertEqual(ensure_project_id(self.root), identity)

        separate = self.root / 'separate-project'
        (separate / '.specify').mkdir(parents=True)
        scaffold(separate)
        self.assertNotEqual(read_document(separate, 'features.yaml')['project_id'], identity)

    def test_legacy_baseline_can_receive_identity_on_demand(self):
        from sdd_core.records import read_document, write_document

        (self.root / '.specify').mkdir()
        scaffold(self.root)
        legacy = read_document(self.root, 'features.yaml')
        del legacy['project_id']
        write_document(self.root, 'features.yaml', legacy)

        validate(self.root)
        identity = ensure_project_id(self.root)
        self.assertEqual(ensure_project_id(self.root), identity)
        expected = dict(legacy, project_id=identity)
        self.assertEqual(read_document(self.root, 'features.yaml'), expected)

    def test_empty_install_and_repeat_update_need_no_json_or_manual_core_commands(self):
        self.assertEqual(self.run_setup()['status'], 'complete')
        self.assertTrue((self.root / RUNNER).is_file())
        self.assertTrue((self.root / SETUP).is_file())
        baseline = {p.name: p.read_bytes() for p in (self.root / '.specify/baseline').iterdir()}
        self.assertEqual(self.run_setup('update')['status'], 'complete')
        self.assertEqual(baseline, {p.name: p.read_bytes() for p in (self.root / '.specify/baseline').iterdir()})
        self.assertIn(('integration', 'upgrade', 'codex'), self.calls)

    def test_update_rejects_saved_flask_server_before_official_changes(self):
        self.run_setup()
        saved = json.loads((self.root / SETUP).read_text())
        saved['check'] = ['.venv/bin/python', '-m', 'flask', '--app', 'app', 'run']
        (self.root / SETUP).write_text(json.dumps(saved))
        calls = list(self.calls)
        with self.assertRaisesRegex(ValueError, 'Flask 서버 실행.*--check'):
            self.run_setup('update')
        self.assertEqual(self.calls, calls)
        self.assertEqual(json.loads((self.root / SETUP).read_text()), saved)

    def test_explicit_pass_skips_app_check_without_clearing_existing_restriction(self):
        self.run_setup()
        marker_path = self.root / PROJECT
        marker = json.loads(marker_path.read_text())
        marker['quality']['global_blocked'] = True
        marker_path.write_text(json.dumps(marker))
        command = ['.venv/bin/python', '-m', 'flask', '--app', 'app', 'run']
        settings = json.loads((self.root / SETUP).read_text())
        settings['check'] = command
        (self.root / SETUP).write_text(json.dumps(settings))
        messages = []
        result = setup(self.root, 'update', 'codex', yes=True, check='pass', emit=messages.append)
        self.assertEqual(result['status'], 'complete')
        self.assertTrue(any('앱 테스트·빌드 검사는 실행하지 않았습니다.' in message for message in messages))
        self.assertEqual(json.loads((self.root / SETUP).read_text())['check'], command)
        self.assertEqual(json.loads(marker_path.read_text())['quality'], marker['quality'])

    def test_retry_recognizes_interrupted_managed_runner_but_preserves_user_edit(self):
        self.run_setup()
        with TemporaryDirectory() as folder:
            cache = Path(folder).resolve()
            environment = cache / ('runtime-' + 'a' * 20)
            executable = environment / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
            package = environment / 'site-packages'
            executable.parent.mkdir(parents=True)
            executable.touch()
            (package / 'sdd_core').mkdir(parents=True)
            (package / 'sdd_core/cli.py').touch()
            (environment / '.ready').write_text('a' * 64)
            (self.root / SETUP).write_text(json.dumps({'agent': 'codex', 'check': None}))
            runner = self.root / RUNNER
            managed = runner_bytes(str(executable), str(package))
            runner.write_bytes(managed + b'# local edit\n')
            with patch.dict(os.environ, {'SPEC_THREAD_CACHE': str(cache)}):
                with self.assertRaisesRegex(ValueError, 'Core 실행 파일이 사용자 수정본'):
                    self.run_setup('update', check='pass')
                self.assertTrue(runner.read_bytes().endswith(b'# local edit\n'))
                runner.write_bytes(managed)
                self.assertEqual(self.run_setup('update', check='pass')['status'], 'complete')
            self.assertEqual(runner.read_bytes(), runner_bytes())

    def test_runner_works_from_project_without_path_or_pythonpath_setup(self):
        self.run_setup()
        import os
        env = dict(os.environ)
        env.pop('PYTHONPATH', None)
        result = subprocess.run([sys.executable, str(self.root / RUNNER), 'version-check'],
                                cwd=self.root, env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_existing_application_and_official_constitution_preserved(self):
        (self.root / 'app.py').write_text('original app\n')
        (self.root / '.specify/memory').mkdir(parents=True)
        (self.root / '.specify/memory/constitution.md').write_text('approved intent\n')
        self.state = {'status': 'ok', 'installed_integrations': ['codex']}
        self.run_setup()
        self.assertEqual((self.root / 'app.py').read_text(), 'original app\n')
        self.assertEqual((self.root / '.specify/memory/constitution.md').read_text(), 'approved intent\n')

    def test_custom_official_skill_blocks_before_any_write(self):
        (self.root / '.specify').mkdir()
        self.state = {'status': 'warning', 'installed_integrations': ['codex'], 'modified_managed_files': 1}
        with self.assertRaisesRegex(ValueError, '수정한 Spec Kit'):
            self.run_setup()
        self.assertEqual(self.calls, [])
        self.assertFalse((self.root / PROJECT).exists())

    def test_other_agent_is_not_silently_replaced(self):
        (self.root / '.specify').mkdir()
        self.state = {'status': 'ok', 'installed_integrations': ['claude']}
        with self.assertRaisesRegex(ValueError, '다른 Spec Kit'):
            self.run_setup()
        self.assertEqual(self.calls, [])

    def test_custom_harness_skill_blocks_update_before_official_writes(self):
        self.run_setup()
        self.calls.clear()
        path = self.root / '.agents/skills/sdd-init/SKILL.md'
        path.write_text('user customization')
        with self.assertRaisesRegex(ValueError, '사용자 수정'):
            self.run_setup('update')
        self.assertEqual(self.calls, [])
        self.assertEqual(path.read_text(), 'user customization')

    def test_cancel_does_not_initialize_project(self):
        result = setup(self.root, 'install', 'codex', ask=lambda _: 'n', emit=lambda _: None)
        self.assertEqual(result['status'], 'cancelled')
        self.assertEqual(self.calls, [])
        self.assertFalse((self.root / '.specify').exists())

    def test_mismatched_official_runtime_is_rejected(self):
        with patch('sdd_core.setup.version', return_value='0.1.6'):
            with self.assertRaisesRegex(ValueError, '1.4.0'):
                self.run_setup()
        self.assertEqual(self.calls, [])

    def test_real_project_check_is_saved_and_reused_without_reentering(self):
        (self.root / 'check.py').write_text('assert 2+2==4\n')
        command = f'{sys.executable} check.py'
        self.run_setup(check=command)
        self.run_setup('update', ask=lambda _: self.fail('should not prompt'))
        saved = json.loads((self.root / SETUP).read_text())
        self.assertEqual(saved['check'], [sys.executable, 'check.py'])

    def install_registered_check(self):
        from sdd_core.records import read_document,write_document
        self.run_setup()
        identifier='01951d7f-b507-7200-8000-000000000001'
        spec=self.root/'specs/feature';spec.mkdir(parents=True)
        for name in ('spec.md','plan.md','tasks.md'):(spec/name).write_text('# Existing intent\n')
        (self.root/'basis.md').write_text('Existing verification policy\n')
        (self.root/'check.py').write_text("from pathlib import Path; assert Path('templates/page.html').read_text()=='original'; p=Path('runs.log'); p.write_text((p.read_text() if p.exists() else '')+'run\\n')\n")
        (self.root/'templates').mkdir();(self.root/'templates/page.html').write_text('original')
        document=read_document(self.root,'features.yaml')
        document['features']=[{'id':identifier,'name':'Feature','status':'active','spec_path':'specs/feature','dependencies':[]}]
        write_document(self.root,'features.yaml',document)
        command=[sys.executable,'check.py']
        gate={'id':'existing-tests','rationale':'Existing project check','targets':'$scope','required':True,'mandatory':True,
              'profiles':['lightweight','standard','strict'],'required_for':['verify'],'kind':'command','command':command,
              'paths':['check.py'],'evidence':['$execution'],'evidence_requirement':'Real execution log'}
        policy={'schema_version':1,'status':'configured','reason':'Existing check','basis':['basis.md'],'project':{'gates':[gate]},'features':{}}
        write_document(self.root,'verification.yaml',policy)
        return policy,gate

    def test_default_update_reuses_registered_checks_without_prompt_or_duplicates(self):
        from copy import deepcopy
        from sdd_core.records import write_document
        policy,gate=self.install_registered_check()
        duplicate=deepcopy(gate);duplicate['id']='same-command';policy['project']['gates'].append(duplicate)
        write_document(self.root,'verification.yaml',policy)
        result=self.run_setup('update',ask=lambda _:self.fail('registered check should not prompt'))
        self.assertEqual((self.root/'runs.log').read_text(),'run\n')
        self.assertEqual(result['app_validation'],{'status':'passed','source':'verification_policy'})
        saved=json.loads((self.root/SETUP).read_text());self.assertIsNone(saved['check'])
        self.assertEqual(saved['app_validation'],result['app_validation'])

    def test_registered_default_replaces_saved_server_with_real_check(self):
        self.install_registered_check()
        settings=json.loads((self.root/SETUP).read_text());settings['check']=['flask','run']
        (self.root/SETUP).write_text(json.dumps(settings))
        result=self.run_setup('update',ask=lambda _:self.fail('registered policy should not prompt'))
        self.assertEqual(result['app_validation']['source'],'verification_policy')
        self.assertIsNone(json.loads((self.root/SETUP).read_text())['check'])
        self.assertEqual((self.root/'runs.log').read_text(),'run\n')

    def test_saved_valid_check_is_preserved_alongside_current_policy(self):
        self.install_registered_check()
        (self.root/'extra.py').write_text("from pathlib import Path; Path('extra.log').write_text('passed')\n")
        settings=json.loads((self.root/SETUP).read_text());settings['check']=[sys.executable,'extra.py']
        (self.root/SETUP).write_text(json.dumps(settings))
        result=self.run_setup('update',ask=lambda _:self.fail('should not prompt'))
        self.assertEqual(result['app_validation']['source'],'saved_and_policy')
        self.assertEqual((self.root/'extra.log').read_text(),'passed')
        self.assertEqual((self.root/'runs.log').read_text(),'run\n')
        self.assertEqual(json.loads((self.root/SETUP).read_text())['check'],[sys.executable,'extra.py'])

    def test_skip_is_explicit_once_and_next_default_runs_policy_and_blocks_failure(self):
        self.install_registered_check()
        result=self.run_setup('update',check='pass')
        self.assertEqual(result['app_validation']['status'],'skipped')
        self.assertFalse((self.root/'runs.log').exists())
        # The next normal update executes the real check and detects a broken template.
        (self.root/'templates/page.html').write_text('broken')
        with self.assertRaisesRegex(ValueError,'품질 검사'):
            self.run_setup('update',ask=lambda _:self.fail('registered policy should be used'))
        saved=json.loads((self.root/SETUP).read_text())
        self.assertEqual(saved['app_validation']['status'],'failed')
        self.assertTrue(json.loads((self.root/PROJECT).read_text())['quality']['global_blocked'])

    def test_quality_failure_is_not_reported_as_success(self):
        (self.root / 'check.py').write_text('raise SystemExit(3)\n')
        with self.assertRaisesRegex(ValueError, '품질 검사'):
            self.run_setup(check=f'{sys.executable} check.py')
        settings = json.loads((self.root / SETUP).read_text())
        self.assertEqual(settings['check'], [sys.executable, 'check.py'])
        self.assertNotIn('core_version', settings)
        self.assertTrue(json.loads((self.root / PROJECT).read_text())['quality']['global_blocked'])

    def test_custom_project_runner_is_not_overwritten(self):
        self.run_setup()
        path = self.root / RUNNER
        path.write_text('user runner')
        with self.assertRaisesRegex(ValueError, '사용자 수정본'):
            self.run_setup('update')
        self.assertEqual(path.read_text(), 'user runner')

    def test_active_project_cannot_keep_initial_baseline_only_check(self):
        from sdd_core.records import read_document, write_document
        self.run_setup()
        folder = self.root / 'specs/example'
        folder.mkdir(parents=True)
        (folder / 'spec.md').write_text('# Existing spec\n')
        (folder / 'plan.md').write_text('# Existing plan\n')
        (self.root / 'check.py').write_text('assert True\n')
        data = read_document(self.root, 'features.yaml')
        data['features'] = [{'id': '01951d7f-b507-7200-8000-000000000001', 'name': 'example',
                             'status': 'active', 'spec_path': 'specs/example', 'dependencies': []}]
        write_document(self.root, 'features.yaml', data)
        prompts = []
        def answer(text):
            prompts.append(text)
            return f'{sys.executable} check.py'
        self.run_setup('update', ask=answer)
        self.assertEqual(len(prompts), 1)
        self.assertIn('테스트·빌드', prompts[0])
        self.assertEqual(json.loads((self.root / SETUP).read_text())['check'], [sys.executable, 'check.py'])

    def test_bootstrap_relays_piped_answers_to_runtime_child(self):
        import io
        import os
        import runpy
        from types import SimpleNamespace
        launcher = Path(__file__).resolve().parents[1] / 'specthread'
        module = runpy.run_path(str(launcher), run_name='test_launcher')
        def create_environment(folder):
            Path(folder).mkdir(parents=True, exist_ok=True)
        with patch.dict(os.environ, {'SPEC_THREAD_CACHE': str(self.root / 'cache')}), \
             patch.object(sys, 'argv', ['specthread', 'install', '--project', str(self.root), '--agent', 'codex', '--yes']), \
             patch.object(sys, 'stdin', io.StringIO('project test command\ny\n')), \
             patch('venv.EnvBuilder.create', side_effect=create_environment), \
             patch('subprocess.run', return_value=SimpleNamespace(returncode=0)) as run:
            self.assertEqual(module['main'](), 0)
        self.assertEqual(run.call_args.kwargs['input'], 'project test command\ny\n')
        self.assertIn('-I', run.call_args.args[0])

    def test_ssl_failure_can_retry_with_trusted_pypi_and_windows_launcher(self):
        import runpy
        from types import SimpleNamespace
        module = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'specthread'))
        environment = self.root / 'runtime'
        environment.mkdir()
        calls = []

        def pip(argv, *, stdout, stderr, env=None):
            calls.append(argv)
            if len(calls) == 1:
                stdout.write('SSLError: CERTIFICATE_VERIFY_FAILED\n')
                return SimpleNamespace(returncode=1)
            self.assertEqual(env['PYTHONIOENCODING'], 'utf-8')
            self.assertEqual(env['PYTHONUTF8'], '1')
            self.assertEqual(argv.count('--trusted-host'), 2)
            self.assertIn('pypi.org', argv)
            self.assertIn('files.pythonhosted.org', argv)
            self.assertIn('pypi.org', env['PIP_TRUSTED_HOST'].split())
            return SimpleNamespace(returncode=0)

        with patch('venv.EnvBuilder.create'), patch('subprocess.run', side_effect=pip), \
             patch('builtins.input', return_value='y'):
            self.assertTrue(module['install_packages'](environment, ['local'], False, interactive=True))
        launcher = module['launcher_script'](Path('C:/Apps with spaces/python.exe'), windows=True)
        self.assertIn('cd /d "%~dp0"', launcher)
        self.assertIn('specthread_monitor.server --launcher %*', launcher)

    def test_monitor_hook_add_on_preserves_existing_claude_settings(self):
        import runpy
        module = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'specthread'))
        folder = self.root / '.claude'
        folder.mkdir()
        settings = folder / 'settings.local.json'
        user_hook = {'hooks': [{'type': 'command', 'command': 'user-check'}]}
        settings.write_text(json.dumps({'permissions': {'deny': ['Edit']}, 'hooks': {'Stop': [user_hook]}}))
        _, text = module['prepare_hooks'](self.root, 'claude', Path(sys.executable), 8)
        settings.write_text(text)
        _, repeated = module['prepare_hooks'](self.root, 'claude', Path(sys.executable), 8)
        self.assertEqual(text, repeated)
        config = json.loads(text)
        self.assertEqual(config['permissions'], {'deny': ['Edit']})
        self.assertEqual(config['hooks']['Stop'][0], user_hook)
        self.assertEqual(config['hooks']['Stop'][1]['hooks'][0]['timeout'], 8)

    def test_windows_hooks_have_shell_safe_paths_and_replace_themselves(self):
        import base64
        import runpy
        module = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'specthread'))
        for agent in ('claude', 'codex'):
            path, text = module['prepare_hooks'](self.root, agent, Path(r"C:\한글 App\O'Brien\python.exe"), 5, windows=True)
            config = json.loads(text)
            handler = config['hooks']['Stop'][0]['hooks'][0]
            self.assertNotIn('args', handler)
            command = handler['command' if agent == 'claude' else 'commandWindows']
            self.assertTrue(command.isascii())
            script = base64.b64decode(command.split('-EncodedCommand ')[1]).decode('utf-16-le')
            self.assertIn(r"'C:\한글 App\O''Brien\python.exe'", script)
            self.assertIn("'-X' 'utf8'", script)
            path.parent.mkdir(exist_ok=True)
            path.write_text(text, encoding='utf-8')
            self.assertEqual(module['prepare_hooks'](self.root, agent, Path(r"C:\한글 App\O'Brien\python.exe"), 5, windows=True)[1], text)

    def test_update_refreshes_an_installed_monitor(self):
        import io
        import os
        import runpy
        from types import SimpleNamespace
        module = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'specthread'))
        marker = self.root / PROJECT
        marker.parent.mkdir(exist_ok=True)
        marker.write_text(json.dumps({'agent': 'codex'}), encoding='utf-8')
        (self.root / ('monitor.cmd' if os.name == 'nt' else 'monitor')).write_text('# SpecThread managed Monitor launcher\n', encoding='utf-8')
        with patch.dict(os.environ, {'SPEC_THREAD_CACHE': str(self.root / 'cache')}), patch.object(sys, 'argv', ['specthread', 'update', '--project', str(self.root), '--yes']), patch.object(sys, 'stdin', io.StringIO('')), patch.dict(module['main'].__globals__, {'install_packages': lambda folder, *a, **kw: Path(folder).mkdir(parents=True, exist_ok=True)}), patch('subprocess.run', return_value=SimpleNamespace(returncode=0)), patch.dict(module['main'].__globals__, {'install_monitor': unittest.mock.Mock()}) as globals_:
            self.assertEqual(module['main'](), 0)
            globals_['install_monitor'].assert_called_once()

    def test_user_can_change_saved_app_check_inside_same_update_command(self):
        (self.root / 'old.py').write_text('assert True\n')
        (self.root / 'new.py').write_text('assert 1 == 1\n')
        self.run_setup(check=f'{sys.executable} old.py')
        answers = iter(['c', f'{sys.executable} new.py', 'y'])
        result = setup(self.root, 'update', 'codex', ask=lambda _: next(answers), emit=lambda _: None)
        self.assertEqual(result['status'], 'complete')
        self.assertEqual(json.loads((self.root / SETUP).read_text())['check'], [sys.executable, 'new.py'])

    def test_unregistered_official_skill_is_not_forced_overwritten(self):
        folder = self.root / '.agents/skills/speckit-specify'
        folder.mkdir(parents=True)
        path = folder / 'SKILL.md'
        path.write_text('unregistered user content')
        with self.assertRaisesRegex(ValueError, '설치 기록 없는'):
            self.run_setup()
        self.assertEqual(path.read_text(), 'unregistered user content')
        self.assertEqual(self.calls, [])

    def test_retry_does_not_drop_failed_app_check_on_empty_baseline(self):
        path = self.root / 'check.py'
        path.write_text('raise SystemExit(3)\n')
        with self.assertRaisesRegex(ValueError, '품질 검사'):
            self.run_setup(check=f'{sys.executable} check.py')
        with self.assertRaisesRegex(ValueError, '품질 검사'):
            self.run_setup('update')
        path.write_text('assert 2 + 2 == 4\n')
        self.assertEqual(self.run_setup('update')['status'], 'complete')


    def test_mode_defaults_and_selected_mode_survive_update(self):
        from sdd_core.workspaces import config,mode
        self.run_setup()
        self.assertEqual(config(self.root)['mode'],'direct')
        mode(self.root,'isolated')
        self.run_setup('update')
        self.assertEqual(config(self.root)['mode'],'isolated')

    def test_new_install_can_select_isolated_without_extra_commands(self):
        from sdd_core.workspaces import config
        self.run_setup(development_mode='isolated')
        self.assertEqual(config(self.root)['mode'],'isolated')


    def test_invalid_mode_blocks_before_any_official_write(self):
        with self.assertRaisesRegex(ValueError,'개발 모드'):
            self.run_setup(development_mode='unsupported')
        self.assertEqual(self.calls,[])
        self.assertFalse((self.root/PROJECT).exists())


class SetupEncodingTest(unittest.TestCase):
    def test_official_child_uses_utf8_even_with_cp949_environment(self):
        import os
        from sdd_core.setup import official
        original = subprocess.run
        control = original([sys.executable, '-c', "print('한글 \U0001f9f5')"],
                           env={**os.environ, 'PYTHONIOENCODING': 'cp949', 'PYTHONUTF8': '0'},
                           capture_output=True)
        self.assertNotEqual(control.returncode, 0)
        self.assertIn(b'cp949', control.stderr)
        def run(argv, **options):
            self.assertEqual(options['encoding'], 'utf-8')
            self.assertEqual(options['env']['PYTHONIOENCODING'], 'utf-8')
            return original([sys.executable, '-c', 'import json; print(json.dumps({"value": "한글 \U0001f9f5"}, ensure_ascii=False))'], **options)
        with TemporaryDirectory() as root, patch.dict(os.environ, {'PYTHONIOENCODING': 'cp949', 'PYTHONUTF8': '0'}), patch('sdd_core.setup.subprocess.run', side_effect=run):
            self.assertEqual(official(Path(root), capture=True), {'value': '한글 \U0001f9f5'})


class CheckCommandParsingTest(unittest.TestCase):
    def test_windows_argv_roundtrip_preserves_paths_quotes_and_empty_arguments(self):
        from sdd_core.setup import split_check_command
        examples = [
            ['python', r'tests\test_app.py'],
            [r'C:\Program Files\Python\python.exe', '-m', 'pytest', r'tests\unit'],
            ['python', '-c', 'print("한글 공백")', 'C:' + chr(92) + '한글 앱' + chr(92)],
            ['python', 'a"b', '', 'end\\', 'two\\\\"quotes'],
            ['python', r'\\server\share\test.py', '$literal', '&', '|'],
        ]
        for argv in examples:
            with self.subTest(argv=argv):
                self.assertEqual(split_check_command(subprocess.list2cmdline(argv), windows=True), argv)
        self.assertEqual(split_check_command('python "tests folder"\\unit', windows=True), ['python', 'tests folder\\unit'])

    def test_unclosed_windows_quote_is_rejected(self):
        from sdd_core.setup import split_check_command
        with self.assertRaisesRegex(ValueError, '큰따옴표'):
            split_check_command('python "tests folder', windows=True)

    def test_posix_quote_and_escape_behavior_is_unchanged(self):
        from sdd_core.setup import split_check_command
        self.assertEqual(split_check_command("python 'tests folder/test.py' test\\ file", windows=False),
                         ['python', 'tests folder/test.py', 'test file'])

    def test_both_check_input_routes_use_platform_parser_and_saved_argv_is_untouched(self):
        from sdd_core.setup import select_quality, split_check_command
        from sdd_core.records import read_document, write_document
        with TemporaryDirectory() as directory:
            root=Path(directory);(root/'.specify').mkdir();scaffold(root)
            (root/'check.py').write_text('print("check")')
            def windows(text):return split_check_command(text, windows=True)
            with patch('sdd_core.setup.split_check_command', side_effect=windows) as parser:
                command,_=select_quality(root,{},r'python tests\test_app.py',lambda _:self.fail('Must not prompt'))
                self.assertEqual(command,['python',r'tests\test_app.py']);self.assertEqual(parser.call_count,1)
                features=read_document(root,'features.yaml')
                features['features']=[{'id':'01951d7f-b507-7200-8000-000000000001','status':'active'}]
                write_document(root,'features.yaml',features)
                command,_=select_quality(root,{},None,lambda _:r'python tests\unit')
                self.assertEqual(command,['python',r'tests\unit']);self.assertEqual(parser.call_count,2)
                saved=['python',r'tests\unit']
                command,_=select_quality(root,{'check':saved},None,lambda _:self.fail('Saved argv must not prompt'))
                self.assertEqual(command,saved);self.assertEqual(parser.call_count,2)
