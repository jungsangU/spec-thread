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

    def execute(self, action, *, monitor_error=False, core_error=False):
        with TemporaryDirectory(prefix='한글 앱 ') as temporary:
            root = Path(temporary);marker = root / '.specify/spec-thread.json'
            if action == 'update':
                marker.parent.mkdir();marker.write_text(json.dumps({'agent':'codex'}), encoding='utf-8')
                (root / 'specthread').write_bytes(self.legacy('python3').replace(b'\n', b'\r\n'))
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
            argv = ['specthread',action,'--project',str(root),'--agent','codex','--yes']
            if action == 'install':argv.append('--monitor')
            output = io.StringIO()
            with patch.dict(os.environ, {'SPEC_THREAD_CACHE':str(root/'cache')}), patch.object(sys,'argv',argv), patch.object(sys,'stdin',io.StringIO('')), redirect_stdout(output), patch.dict(self.module['main'].__globals__, {
                    'install_packages':lambda folder,*args,**kwargs:Path(folder).mkdir(parents=True,exist_ok=True),
                    'install_monitor':monitor}), patch('subprocess.run',side_effect=child):
                if monitor_error:
                    with self.assertRaisesRegex(ValueError,'Monitor installation failed'):self.module['main']()
                else:self.assertEqual(self.module['main'](),2 if core_error else 0)
            if not monitor_error and not core_error:
                self.assertIn('TEST monitor actual work',output.getvalue())
                self.assertLess(output.getvalue().index('TEST monitor actual work'),output.getvalue().index('완료했습니다.'))
                self.assertLess(output.getvalue().index('완료했습니다.'),output.getvalue().index('$sdd-init'))
                self.assertEqual(calls,['core','monitor'])
                self.assertNotIn(b'python = \'python3\'',(root/'specthread').read_bytes())
            else:
                self.assertNotIn('완료했습니다.',output.getvalue())
                self.assertNotIn('$sdd-init',output.getvalue())
                self.assertEqual(calls,['core'] if core_error else ['core','monitor'])

    def test_install_and_update_finish_only_after_monitor(self):
        for action in ('install','update'):
            with self.subTest(action=action):self.execute(action)

    def test_monitor_failure_never_announces_overall_success(self):
        self.execute('update',monitor_error=True)

    def test_core_failure_never_starts_monitor_or_announces_success(self):
        self.execute('update',core_error=True)
