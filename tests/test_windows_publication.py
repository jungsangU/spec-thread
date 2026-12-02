"""Regression tests for Windows transport and selective Team publication."""
import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from uuid import uuid4
from sdd_core.baseline import scaffold
from sdd_core.records import read_document,write_document
from sdd_core.team_snapshot import snapshot

ROOT=Path(__file__).resolve().parents[1]
def launcher(name):
    loader=importlib.machinery.SourceFileLoader('test_'+name.replace('-','_'),str(ROOT/name))
    spec=importlib.util.spec_from_loader(loader.name,loader);module=importlib.util.module_from_spec(spec);loader.exec_module(module);return module

class WindowsPublicationTest(unittest.TestCase):
    def test_handoff_preserves_unicode_spaces_quotes_and_grandchild_utf8(self):
        module=launcher('specthread')
        with TemporaryDirectory(prefix='한글 app ') as temporary:
            root=Path(temporary);(root/'specthread_sync').mkdir()
            (root/'specthread_sync/__init__.py').touch()
            (root/'specthread_sync/project.py').write_text('import json,os,subprocess,sys\nprint(json.dumps(sys.argv[1:],ensure_ascii=False))\nsubprocess.run([sys.executable,"-c",\'print("손자 한글")\'],check=True)\n',encoding='utf-8')
            data=module.app_launcher_bytes(sys.executable).replace(b'"-I", ',b'')
            path=root/'specthread';path.write_bytes(data)
            args=['publish','-m','공백 "인용"과 한글','C:\\Users\\한글 이름\\app']
            result=subprocess.run([sys.executable,str(path),*args],cwd=root,capture_output=True,encoding='utf-8',timeout=10,env={**os.environ,'PYTHONPATH':str(root),'PYTHONIOENCODING':'cp949'})
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertIn(json.dumps(args,ensure_ascii=False),result.stdout)
            self.assertIn('손자 한글',result.stdout)
            path.write_bytes(module.app_launcher_bytes(sys.executable));self.assertTrue(module.app_launcher_is_managed(path))
            path.write_bytes(path.read_bytes()+b'# user change\n');self.assertFalse(module.app_launcher_is_managed(path))

    def test_gate_execution_overrides_cp949_for_child_and_grandchild(self):
        from sdd_core.checks import run_checks
        with TemporaryDirectory(prefix='한글 앱 🌿 ') as temporary:
            root=Path(temporary)
            child=root/'child.py'
            child.write_text('import subprocess,sys\nprint("자식 한글 🌿",flush=True)\nsubprocess.run([sys.executable,"-c",\'print("손자 한글 🌿")\'],check=True)\n',encoding='utf-8')
            with patch.dict(os.environ,{'PYTHONUTF8':'0','PYTHONIOENCODING':'cp949'}):
                result=run_checks(root,[[sys.executable,str(child)]])[0]
            self.assertEqual(result['exit_code'],0)
            self.assertIn('자식 한글 🌿',result['stdout'])
            self.assertIn('손자 한글 🌿',result['stdout'])
            self.assertNotIn('\ufffd',result['stdout'])

    def test_team_uses_module_not_inline_python(self):
        module=launcher('specthread-team')
        with TemporaryDirectory() as temp:
            # No inline -c statement can be destroyed by Windows argument parsing.
            command=module.team_command(Path(temp),Path(temp)/'한글 팀.sqlite')
            self.assertNotIn('-c',command);self.assertIn('-m',command)
            self.assertIn('specthread_team.cli',command)

    def test_snapshot_ignores_open_and_bad_completed_records(self):
        with TemporaryDirectory() as temp:
            root=Path(temp);(root/'.specify').mkdir();scaffold(root)
            feature=str(uuid4());done=str(uuid4())
            document=read_document(root,'features.yaml');document['features']=[{'id':feature,'name':'기존 기능','status':'active','dependencies':[]}];write_document(root,'features.yaml',document)
            base={'id':done,'status':'completed','declared_features':[feature],'actual_features':[feature],'validation':{'status':'passed','gate_status':[{'id':'tests','status':'PASS'}]}}
            works=read_document(root,'work-items.yaml');works['work_items']=[base,{**base,'id':str(uuid4()),'validation':{'status':'passed'}},{'id':str(uuid4()),'status':'in_progress','declared_features':None}];write_document(root,'work-items.yaml',works)
            with patch('sdd_core.baseline.validate',side_effect=AssertionError('full validation must not run')):
                result=snapshot(root)
            self.assertTrue(result['partial']);self.assertEqual(result['excluded_count'],1)
            self.assertEqual([r['id'] for r in result['records'] if r['kind']=='work_item'],[done])
            works['work_items'].append(base)
            import yaml
            (root/'.specify/baseline/work-items.yaml').write_text(yaml.safe_dump(dict(works)),encoding='utf-8')
            self.assertFalse(any(r['kind']=='work_item' for r in snapshot(root)['records']))

    @unittest.skipUnless(os.name=='nt','requires Windows cmd')
    def test_windows_batch_path_and_message_quoting(self):
        module=launcher('specthread')
        with TemporaryDirectory(prefix='한글 공백 ') as temp:
            root=Path(temp);script=root/'probe.py';script.write_text('import json,os,sys\nprint(json.dumps([sys.argv[1:],os.getenv("PYTHONUTF8")],ensure_ascii=False))',encoding='utf-8')
            data=module.app_cmd_bytes(sys.executable).replace(b'"%~dp0specthread"',b'"%~dp0probe.py"')
            cmd=root/'specthread.cmd';cmd.write_bytes(data)
            result=subprocess.run([str(cmd),'publish','-m','한글 공백'],capture_output=True,encoding='utf-8',timeout=10)
            self.assertEqual(result.returncode,0,result.stderr);self.assertEqual(json.loads(result.stdout),[['publish','-m','한글 공백'],'1'])


class WindowsCheckCommandTest(unittest.TestCase):
    @unittest.skipUnless(os.name == 'nt', 'Requires native Windows command-line execution')
    def test_parser_matches_native_python_argument_transport(self):
        from sdd_core.setup import split_check_command
        payload = [r'tests\unit', '한글 폴더', 'a"b', '', 'trailing' + chr(92)]
        argv = [sys.executable, '-c', 'import json,sys; print(json.dumps(sys.argv[1:],ensure_ascii=True))', *payload]
        command = subprocess.list2cmdline(argv)
        self.assertEqual(split_check_command(command, windows=True), argv)
        native = subprocess.run(command, capture_output=True, text=True, encoding='utf-8', timeout=10)
        self.assertEqual(native.returncode, 0, native.stderr)
        self.assertEqual(json.loads(native.stdout), payload)
