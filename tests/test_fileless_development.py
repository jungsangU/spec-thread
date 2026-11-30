import io
import json
from pathlib import Path
import sys
import threading
import time
import unittest
from unittest.mock import patch

import test_verification_profiles as fixture
from sdd_core import development
from sdd_core.cli import main
from sdd_core.evidence import current_result
from sdd_core.gates import execute_gate, work_item
from sdd_core.inputs import parse,read_stdin
from sdd_core.records import read_document


class FilelessDevelopmentTest(unittest.TestCase):
    def setUp(self):
        self.f=fixture.VerificationProfilesTest('test_lightweight_minimum_and_missing_procedures_block_completion')
        self.f.setUp();self.addCleanup(self.f.doCleanups);self.root=self.f.root
        self.f.analyze();self.f.catalog_gate()

    def invoke(self,*args,data=None):
        with patch('sys.stdin',io.StringIO(json.dumps(data) if isinstance(data,dict) else data or '')):
            return self.f.cli(*args)

    def enter(self):
        code,out,error=self.invoke('develop-enter',fixture.A,'--agent','codex','--stdin',data={'objective':'Add existing callback button'})
        self.assertEqual(code,0,error);return json.loads(out)['work_item']

    def prepare(self,id,**changes):
        (self.root/'specs/a/tasks.md').write_text('- [ ] T001 Add button using existing callback\n')
        plan={'profile':self.f.classification(),'procedures':{'plan':{'status':'reused','conclusion':'Existing design unchanged','evidence':['specs/a/plan.md']},
              'tasks':{'status':'done','conclusion':'Only scoped button task updated','evidence':['specs/a/tasks.md']}}}
        plan.update(changes)
        return self.invoke('develop-prepare',id,'--stdin','--apply',data=plan)

    def test_enter_prepare_finish_fileless_and_no_duplicate_test_execution(self):
        before={p.relative_to(self.root).as_posix() for p in self.root.rglob('*.json')}
        id=self.enter();code,out,error=self.prepare(id);self.assertEqual(code,0,error)
        self.assertEqual(json.loads(out)['status'],'in_progress')
        plan={'findings':[{'assessment':'SAFE','evidence':'Button invokes existing callback, no API/data changes'}],
              'development_context':{'changes':'Added existing callback button','outcome':'Existing acceptance tests passed'},
              'procedures':{'implement':{'status':'done','conclusion':'Button behavior implemented and inspected','evidence':['app.py']}}}
        # A real command execution in implementation is already a Gate result.
        self.assertEqual(execute_gate(self.root,id,'project-tests')['status'],'PASS')
        with patch('sdd_core.gates.run_checks',side_effect=AssertionError('must reuse current evidence')):
            code,out,error=self.invoke('develop-finish',id,'--stdin',data=plan)
        self.assertEqual(code,0,error);self.assertEqual(json.loads(out)['status'],'completed')
        self.assertEqual(before,{p.relative_to(self.root).as_posix() for p in self.root.rglob('*.json')})
        item=work_item(self.root,id)[1];self.assertEqual(item['development_context']['changes'],'Added existing callback button')
        self.assertIn('started_at',item);self.assertIn('completed_at',item);self.assertEqual(item['developer']['name'],'Fixture Developer')

    def test_invalid_prepare_has_no_partial_profile_or_gate_or_status(self):
        id=self.enter();before=(self.root/'.specify/baseline/work-items.yaml').read_bytes()
        code,_,_=self.prepare(id,procedures={'plan':{'status':'invented','conclusion':'invalid','evidence':['basis.md']}})
        self.assertEqual(code,1);self.assertEqual(before,(self.root/'.specify/baseline/work-items.yaml').read_bytes())

    def test_strict_preview_and_stale_approval_are_atomic(self):
        id=self.enter();plan={'profile':self.f.classification(basis=['basis.md#L1'],risks={key:key=='auth' for key in fixture.RISKS},
             considerations={name:{'required':False,'reason':'Specific project scope reviewed'} for name in ('checklist','analyze','converge')})}
        before=(self.root/'.specify/baseline/work-items.yaml').read_bytes()
        code,out,error=self.invoke('develop-prepare',id,'--stdin',data=plan);self.assertEqual(code,0,error)
        preview=json.loads(out);self.assertTrue(preview['approval_required'])
        self.assertEqual(before,(self.root/'.specify/baseline/work-items.yaml').read_bytes())
        self.assertEqual(self.invoke('develop-prepare',id,'--stdin','--apply',data=plan)[0],1)
        (self.root/'basis.md').write_text('changed approval dependency')
        self.assertEqual(self.invoke('develop-prepare',id,'--stdin','--confirm',preview['approval_hash'],data=plan)[0],1)
        self.assertEqual(before,(self.root/'.specify/baseline/work-items.yaml').read_bytes())

    def test_bad_stdin_and_duplicate_sources_do_not_write(self):
        before=(self.root/'.specify/baseline/work-items.yaml').read_bytes()
        for text in ('','{','[]','{"x":1,"x":2}','{"x":NaN}'):
            self.assertEqual(self.invoke('start',fixture.A,'--stdin',data=text)[0],1)
        path=self.root/'context.json';path.write_text('{}')
        self.assertEqual(self.invoke('start',fixture.A,'--context',str(path),'--stdin',data={})[0],1)
        self.assertEqual(before,(self.root/'.specify/baseline/work-items.yaml').read_bytes())

    def test_file_and_stdin_use_identical_profile_schema(self):
        id=self.enter();plan=self.f.classification()
        file=self.f.plan('profile-compat.json',plan)
        code,old,error=self.f.cli('profile',id,file);self.assertEqual(code,0,error)
        code,new,error=self.invoke('profile',id,'--stdin',data=plan);self.assertEqual(code,0,error)
        self.assertEqual(json.loads(old),json.loads(new))

    def test_selective_query_excludes_history_and_scope_is_explicit(self):
        self.enter()
        result=development.query(self.root,feature=fixture.A)
        self.assertNotIn('history',result)
        self.assertEqual(len(development.query(self.root,feature=fixture.A,history=True)['history']),1)
        with self.assertRaises(ValueError):development.query(self.root)
        with self.assertRaises(ValueError):development.query(self.root,document='../../outside.md')
        initial=development.session(self.root,'codex');self.assertNotIn('history',initial);self.assertNotIn('work_items',initial)

    def test_input_timeout_and_size_limits(self):
        class Stalled:
            def isatty(self):return False
            def read(self,n):time.sleep(.1);return '{}'
        start=time.monotonic()
        with self.assertRaisesRegex(ValueError,'대기 시간'):read_stdin(Stalled(),timeout=.01)
        self.assertLess(time.monotonic()-start,.08)
        with self.assertRaisesRegex(ValueError,'1 MiB'):parse(b' '*1048577)

    def test_related_dependency_and_environment_changes_invalidate_pass(self):
        id=self.f.pending();self.f.classify(id);self.f.procedures(id)
        (self.root/'dependency.py').write_text('value=1')
        gate=self.f.command_gate();gate.update(dependency_paths=['dependency.py'],environment_variables=['SPEC_THREAD_TEST_FLAG'],test_level='L1',test_reason='Existing in-process assertion covers the callback')
        gate['id']='dependent-check'
        self.assertEqual(self.f.gate_set(id,[gate],compose=True)[0],0)
        result=execute_gate(self.root,id,'dependent-check');self.assertEqual(result['status'],'PASS')
        definition=work_item(self.root,id)[1]['gate_revisions'][-1]
        bound={**next(g for g in definition['gates'] if g['id']=='dependent-check'),'revision':definition['hash']}
        self.assertEqual(current_result(self.root,result,bound),'PASS')
        with patch.dict('os.environ',{'SPEC_THREAD_TEST_FLAG':'different'}):self.assertEqual(current_result(self.root,result,bound),'STALE')
        (self.root/'dependency.py').write_text('value=2')
        self.assertEqual(current_result(self.root,result,bound),'STALE')

    def test_source_map_record_delta_preserves_other_features_and_rejects_stale(self):
        from sdd_core.evidence import content_hash
        changes=[{'feature_id':fixture.A,'expected':None,'sources':[{'path':'app.py'}]}]
        self.assertEqual(self.invoke('source-map','--stdin',data={'changes':changes})[0],0)
        self.assertEqual(self.invoke('source-map','--stdin',data={'changes':changes})[0],1)
        changes=[{'feature_id':fixture.fixture.B,'expected':None,'sources':[{'path':'app.py'}]}]
        self.assertEqual(self.invoke('source-map','--stdin',data={'changes':changes})[0],0)
        self.assertEqual(len(read_document(self.root,'source-map.yaml')['mappings']),2)

    def test_actual_button_callback_is_l1_without_server_and_plan_unchanged(self):
        import shutil,subprocess
        node=shutil.which('node')
        if not node or not Path(node).is_file():self.skipTest('Node runtime unavailable for existing callback L1 fixture')
        (self.root/'ui.cjs').write_text("exports.mount = (document, action) => { const button = document.createElement('button'); button.textContent='Run existing action'; button.addEventListener('click', action); document.body.append(button); };\n")
        (self.root/'test-ui.cjs').write_text("const assert=require('node:assert/strict');const {mount}=require('./ui.cjs');let handler;let calls=0;let appended;const document={createElement:tag=>{assert.equal(tag,'button');return {addEventListener:(kind,fn)=>{assert.equal(kind,'click');handler=fn}}},body:{append:b=>appended=b}};mount(document,()=>calls++);assert.equal(appended.textContent,'Run existing action');assert.equal(calls,0);handler();assert.equal(calls,1);\n")
        # Existing project verification definitions, not a generated execution plan file.
        policy=read_document(self.root,'verification.yaml');policy['project']['gates'][0].update(command=[node,'test-ui.cjs'],paths=['ui.cjs','test-ui.cjs'],evidence=['$execution'],test_level='L1',test_reason='Actual button event connects to unchanged callback in-process')
        from sdd_core.records import write_document
        write_document(self.root,'verification.yaml',policy)
        plan_path=self.root/'specs/a/plan.md';unchanged=plan_path.read_bytes();mtime=plan_path.stat().st_mtime_ns
        before={p.relative_to(self.root).as_posix() for p in self.root.rglob('*.json')}
        id=self.enter();self.assertEqual(self.prepare(id)[0],0)
        result=self.invoke('develop-finish',id,'--stdin',data={
            'findings':[{'assessment':'SAFE','evidence':'No backend/API/data change; click invoked existing callback once'}],
            'procedures':{'implement':{'status':'done','conclusion':'UI callback and existing L1 tests inspected','evidence':['ui.cjs','test-ui.cjs']}}})
        self.assertEqual(result[0],0,result[2]);self.assertEqual(json.loads(result[1])['status'],'completed')
        self.assertEqual(before,{p.relative_to(self.root).as_posix() for p in self.root.rglob('*.json')})
        self.assertEqual(plan_path.read_bytes(),unchanged);self.assertEqual(plan_path.stat().st_mtime_ns,mtime)
        item=work_item(self.root,id)[1]
        result=item['gate_results']['project-tests'][-1]
        self.assertEqual(result['execution']['command'],[node,'test-ui.cjs']);self.assertEqual(result['execution']['exit_code'],0)
        from sdd_core.team_snapshot import snapshot
        from sdd_core.baseline import ensure_project_id
        ensure_project_id(self.root)
        published=next(row for row in snapshot(self.root)['records'] if row['kind']=='work_item')
        self.assertEqual(published['content']['developer']['name'],'Fixture Developer')
        self.assertEqual(published['content']['validation']['status'],'passed')

    def test_section_query_does_not_treat_fenced_code_as_headings(self):
        (self.root/'specs/a/spec.md').write_text('# Feature\n## Real\ntext\n```python\n## Fake\n```\nmore\n## Next\nnext text\n')
        result=development.query(self.root,document='specs/a/spec.md',section='Real')
        self.assertIn('## Fake',result['text']);self.assertIn('more',result['text']);self.assertNotIn('next text',result['text'])
        with self.assertRaises(ValueError):development.query(self.root,document='specs/a/spec.md',section='Fake')

    def test_killed_stdin_producer_leaves_no_transport_file_or_work_item(self):
        import subprocess
        before=(self.root/'.specify/baseline/work-items.yaml').read_bytes()
        names={p.relative_to(self.root).as_posix() for p in self.root.rglob('*.json')}
        process=subprocess.Popen([sys.executable,'-m','sdd_core.cli','--root',str(self.root),'develop-enter',fixture.A,'--agent','codex','--stdin'],
                                 stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            process.stdin.write(b'{"objective":');process.stdin.flush();time.sleep(.1)
            process.kill();process.communicate(timeout=3)
        finally:
            if process.poll() is None:process.kill();process.wait()
        self.assertEqual(before,(self.root/'.specify/baseline/work-items.yaml').read_bytes())
        self.assertEqual(names,{p.relative_to(self.root).as_posix() for p in self.root.rglob('*.json')})

    def test_combined_prepare_ceo_never_bypasses_active_delegation(self):
        id=self.enter();plan={'profile':self.f.classification(uncertain=True)}
        code,out,error=self.invoke('develop-prepare',id,'--stdin',data=plan);self.assertEqual(code,0,error)
        hash=json.loads(out)['approval_hash'];before=(self.root/'.specify/baseline/work-items.yaml').read_bytes()
        self.assertEqual(self.invoke('develop-prepare',id,'--stdin','--ceo-confirm',hash,data=plan)[0],1)
        self.assertEqual(before,(self.root/'.specify/baseline/work-items.yaml').read_bytes())
        with patch('sdd_core.cli.active_role',return_value=True),patch('sdd_core.office.active_role',return_value=True):
            code,out,error=self.invoke('develop-prepare',id,'--stdin','--ceo-confirm',hash,data=plan)
        self.assertEqual(code,0,error)
        self.assertEqual(work_item(self.root,id)[1]['verification']['revisions'][-1]['approval_mode'],'office_ceo')

    def test_dependency_rename_reuses_existing_approved_refresh_contract(self):
        from sdd_core import revalidation
        id=self.f.pending();self.f.classify(id);self.f.procedures(id)
        (self.root/'dependency.py').write_text('uniqueDependency=2718')
        gate=self.f.command_gate();gate.update(id='dependency-check',dependency_paths=['dependency.py'])
        self.assertEqual(self.f.gate_set(id,[gate],compose=True)[0],0)
        self.assertEqual(execute_gate(self.root,id,'dependency-check')['status'],'PASS')
        (self.root/'dependency.py').rename(self.root/'renamed-dependency.py')
        preview=revalidation.prepare(self.root,id)
        self.assertEqual(preview['renames'],{'dependency.py':'renamed-dependency.py'})
        revised=next(g for g in preview['gates'] if g['id']=='dependency-check')
        self.assertEqual(revised['dependency_paths'],['renamed-dependency.py'])
        result=revalidation.refresh(self.root,id,preview)
        self.assertEqual(result['status'],'PASS')
