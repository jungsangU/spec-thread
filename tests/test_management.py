import io,json,os,sys
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from sdd_core import management as manager

SOURCE=Path(__file__).resolve().parents[1]

class ManagementTest(unittest.TestCase):
    def test_core_update_keeps_legacy_confirmation_and_exact_argv_utf8(self):
        with patch('sdd_core.management.subprocess.call',return_value=0) as call:
            self.assertEqual(manager.main(SOURCE,['update','core','--yes']),0)
            command=call.call_args.args[0]
            self.assertNotIn('--project',command) # legacy remembered-target confirmation remains authoritative
            self.assertIn('-X',command);self.assertIn('utf8',command)
            self.assertEqual(call.call_args.kwargs['env']['PYTHONIOENCODING'],'utf-8')
        with TemporaryDirectory(prefix='한글 앱 ') as tmp,patch('sdd_core.management.subprocess.call',return_value=0) as call:
            self.assertEqual(manager.main(SOURCE,['install','core','--project',tmp,'--agent','claude','--yes']),0)
            command=call.call_args.args[0]
            self.assertEqual(command[command.index('--project')+1],str(Path(tmp).resolve()))
            self.assertIn('claude',command)

    def test_team_install_is_independent_of_project_core_and_skill(self):
        with TemporaryDirectory() as tmp,patch('sdd_core.management.subprocess.call',return_value=0) as call:
            self.assertEqual(manager.main(SOURCE,['install','team','--data-dir',tmp]),0)
            command=call.call_args.args[0]
            self.assertIn(str(SOURCE/'specthread-team'),command)
            self.assertNotIn('--project',command);self.assertNotIn('sdd_core.setup',command)
            self.assertFalse((Path(tmp)/'.specify').exists())

    def test_sync_install_keeps_explicit_ssl_and_noninteractive_options(self):
        with TemporaryDirectory() as tmp,patch.dict(os.environ,{'SPEC_THREAD_CACHE':tmp}),patch('sdd_core.management.load') as load,patch('sys.stdin.isatty',return_value=True),redirect_stdout(io.StringIO()):
            self.assertEqual(manager.main(SOURCE,['update','sync','--ssl-trust','--yes']),0)
            load.return_value.install_packages.assert_called_once_with(Path(tmp).resolve()/'sync/runtime',[str(SOURCE/'sync')],True,interactive=False)
            load.reset_mock()
            self.assertEqual(manager.main(SOURCE,['install','sync']),0)
            self.assertFalse(load.return_value.install_packages.call_args.args[2])

    def test_all_with_product_name_cannot_silently_drop_team_location(self):
        from contextlib import redirect_stderr
        with patch('sdd_core.management.subprocess.call',side_effect=AssertionError('No partial install')),redirect_stderr(io.StringIO()) as output:
            self.assertEqual(manager.main(SOURCE,['install','core','--all','--data-dir','team-location']),1)
            self.assertIn('without a product name',output.getvalue())

    def test_sync_connect_preserves_url_and_project_without_install_directory_cd(self):
        with TemporaryDirectory() as tmp,patch('sdd_core.management.subprocess.call',return_value=0) as call:
            project=Path(tmp).resolve();(project/'specthread').write_text('existing managed runner',encoding='utf-8')
            self.assertEqual(manager.main(SOURCE,['connect','--project',tmp,'https://team.example']),0)
            self.assertEqual(call.call_args.kwargs['cwd'],project)
            self.assertEqual(call.call_args.args[0][-2:],['connect','https://team.example'])

    def test_stop_requires_exact_owned_process_identity(self):
        with TemporaryDirectory() as tmp,patch('sdd_core.management.runtime') as runtime,patch('sdd_core.management.control') as control:
            root=Path(tmp);lease=root/'manager-process.json';lease.write_text(json.dumps({'pid':123,'created':1.2}),encoding='utf-8')
            runtime.return_value=(Path(sys.executable),lease);control.return_value={'running':False}
            options=type('Options',(),{'product':'team','action':'stop'})()
            self.assertFalse(manager.server(SOURCE,options,root,[])['running'])
            control.assert_called_once_with(SOURCE,Path(sys.executable),'stop',{'pid':123,'created':1.2})
            self.assertFalse(lease.exists())

    def test_status_does_not_install_missing_products_or_spawn_agents(self):
        with TemporaryDirectory() as tmp,patch.dict(os.environ,{'SPEC_THREAD_CACHE':tmp}),patch('sdd_core.management.subprocess.call',side_effect=AssertionError('no installer')):
            output=io.StringIO()
            with redirect_stdout(output):self.assertEqual(manager.main(SOURCE,['status','--project',tmp]),0)
            rows=json.loads(output.getvalue());self.assertEqual([row['product'] for row in rows],list(manager.PRODUCTS))
            self.assertFalse(rows[0]['installed']);self.assertFalse(rows[-1]['installed'])
