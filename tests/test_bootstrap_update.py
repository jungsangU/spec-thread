"""Launcher migration and user-visible whole-install completion boundaries."""
import io
import json
import os
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch


class BootstrapUpdateTest(unittest.TestCase):
    def setUp(self):
        # The executable launcher adds its source directory for --all. Restore
        # test-local imports so spawned tests use the same installed Core.
        self.enterContext(patch.object(sys, 'path', sys.path.copy()))
        self.module = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'specthread'))

    def legacy(self, python):
        return (self.module['APP_LAUNCHER_HEADER'] +
                ('import os, sys\nfrom pathlib import Path\nos.chdir(Path(__file__).resolve().parent)\n'
                 f'python = {python!r}\n'
                 'os.execv(python, [python, "-I", "-m", "specthread_sync.project", *sys.argv[1:]])\n').encode())

    def test_known_old_and_current_formats_accept_only_transport_differences(self):
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / 'specthread'
            for python in ('python3', r'C:\한글 App\runtime\python.exe'):
                for body in (self.legacy(python), self.module['app_launcher_bytes'](python)):
                    for header in (b'#!/usr/bin/env python3\n', b'#!/usr/bin/env python\n'):
                        original = body.replace(self.module['APP_LAUNCHER_HEADER'].splitlines(True)[0], header, 1)
                        for data in (original, original.replace(b'\n', b'\r\n'), b'\xef\xbb\xbf' + original.replace(b'\n', b'\r\n')):
                            path.write_bytes(data)
                            self.assertTrue(self.module['app_launcher_is_managed'](path), data)
                            path.write_bytes(data + b'# custom user change\n')
                            self.assertFalse(self.module['app_launcher_is_managed'](path))
            path.write_bytes(self.legacy('python3').replace(b'specthread_sync.project', b'user.project'))
            self.assertFalse(self.module['app_launcher_is_managed'](path))
            path.write_bytes(b'\xffnot utf8')
            self.assertFalse(self.module['app_launcher_is_managed'](path))

    def execute(self, action, *, monitor_error=False, core_error=False, all_products=False, product_error=None, missing_monitor=False):
        with TemporaryDirectory(prefix='한글 앱 ') as temporary:
            root = Path(temporary);marker = root / '.specify/spec-thread.json'
            if action == 'update':
                marker.parent.mkdir();marker.write_text(json.dumps({'agent':'codex'}), encoding='utf-8')
                (root / 'specthread').write_bytes(self.legacy('python3').replace(b'\n', b'\r\n'))
                if not missing_monitor:
                    (root / ('monitor.cmd' if os.name == 'nt' else 'monitor')).write_text('# SpecThread managed Monitor launcher\n', encoding='utf-8')
            calls = []
            def child(argv, **kwargs):
                self.assertIn('--defer-completion', argv)
                calls.append('core')
                marker.parent.mkdir(exist_ok=True);marker.write_text(json.dumps({'agent':'codex'}), encoding='utf-8')
                (root / '.specify/sdd-core').write_text(f'python = {str(Path(argv[0]).absolute())!r}\n', encoding='utf-8')
                return SimpleNamespace(returncode=2 if core_error else 0)
            def monitor(*args, **kwargs):
                calls.append('monitor')
                print('TEST monitor actual work')
                if monitor_error:raise ValueError('Monitor installation failed')
            def product(source, arguments):
                self.assertEqual(arguments[0],action)
                name=arguments[1];calls.append(name)
                self.assertIn('--ssl-trust',arguments)
                if name=='team':
                    self.assertEqual(arguments[arguments.index('--data-dir')+1],str((root/'팀 데이터').resolve()))
                    self.assertNotIn('--project',arguments)
                else:self.assertIn('--yes',arguments)
                return 3 if name==product_error else 0
            argv = ['specthread',action,'--project',str(root),'--agent','codex','--yes']
            if all_products:argv += ['--all','--data-dir',str(root/'팀 데이터'),'--ssl-trust']
            elif action == 'install':argv.append('--monitor')
            output = io.StringIO()
            with patch.dict(os.environ, {'SPEC_THREAD_CACHE':str(root/'cache')}), patch.object(sys,'argv',argv), patch.object(sys,'stdin',io.StringIO('')), redirect_stdout(output), patch.dict(self.module['main'].__globals__, {
                    'install_packages':lambda folder,*args,**kwargs:Path(folder).mkdir(parents=True,exist_ok=True),
                    'install_monitor':monitor}), patch('subprocess.run',side_effect=child), patch('sdd_core.management.main',side_effect=product):
                if monitor_error or product_error:
                    with self.assertRaisesRegex(ValueError,'Monitor installation failed' if monitor_error else '전체 완료가 아닙니다'):self.module['main']()
                else:self.assertEqual(self.module['main'](),2 if core_error else 0)
            if not monitor_error and not core_error and not product_error:
                self.assertIn('TEST monitor actual work',output.getvalue())
                self.assertLess(output.getvalue().index('TEST monitor actual work'),output.getvalue().index('완료했습니다.'))
                self.assertLess(output.getvalue().index('완료했습니다.'),output.getvalue().index('$sdd-init'))
                self.assertEqual(calls,['core','monitor','team','sync'] if all_products else ['core','monitor'])
                if all_products:
                    self.assertEqual(output.getvalue().count('모두 완료했습니다.'),1)
                self.assertNotIn(b'python = \'python3\'',(root/'specthread').read_bytes())
            else:
                self.assertNotIn('완료했습니다.',output.getvalue())
                self.assertNotIn('$sdd-init',output.getvalue())
                expected=['core'] if core_error else ['core','monitor']
                if product_error:expected+=['team'] if product_error=='team' else ['team','sync']
                self.assertEqual(calls,expected)

    def test_install_and_update_finish_only_after_monitor(self):
        for action in ('install','update'):
            with self.subTest(action=action):self.execute(action)

    def test_monitor_failure_never_announces_overall_success(self):
        self.execute('update',monitor_error=True)

    def test_core_failure_never_starts_monitor_or_announces_success(self):
        self.execute('update',core_error=True)

    def test_all_installs_and_updates_each_product_including_missing_monitor(self):
        for action in ('install','update'):
            with self.subTest(action=action):self.execute(action,all_products=True,missing_monitor=True)

    def test_all_stops_on_each_failure_without_false_success(self):
        self.execute('update',all_products=True,core_error=True)
        self.execute('update',all_products=True,monitor_error=True)
        for name in ('team','sync'):
            with self.subTest(product=name):self.execute('update',all_products=True,product_error=name)

    def test_all_rejects_excluding_monitor_before_any_install(self):
        with patch.object(sys,'argv',['specthread','install','--all','--no-monitor']), patch('subprocess.run',side_effect=AssertionError('Must not install')):
            with self.assertRaises(SystemExit) as error:self.module['main']()
            self.assertEqual(error.exception.code,2)
