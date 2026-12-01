import copy,json,sys
from pathlib import Path
import unittest
from unittest.mock import patch
import test_fileless_development as fixture
from sdd_core.governance import run,describe
from sdd_core.gates import work_item

class GovernanceTest(unittest.TestCase):
    setUp=fixture.FilelessDevelopmentTest.setUp
    invoke=fixture.FilelessDevelopmentTest.invoke
    enter=fixture.FilelessDevelopmentTest.enter

    def plan(self):
        (self.root/'specs/a/tasks.md').write_text('- [ ] T001 scoped change\n',encoding='utf-8')
        return {'preparation':{'profile':self.f.classification()},'procedures':{
            'plan':{'status':'reused','conclusion':'Current design checked','evidence':['specs/a/plan.md']},
            'tasks':{'status':'done','conclusion':'Actual tasks checked','evidence':['specs/a/tasks.md']},
            'implement':{'status':'done','conclusion':'Actual implementation checked','evidence':['app.py']}},
            'completion':{'findings':[{'assessment':'SAFE','evidence':'No changed contracts; actual caller inspected'}]}}

    def test_core_continues_to_completion_and_replay_does_not_mutate(self):
        id=self.enter();self.assertEqual(run(self.root,id,{})['next_action'],'semantic_assessment')
        plan=self.plan();plan['completion']['actual_features']=[];result=run(self.root,id,plan);self.assertEqual(result['status'],'completed',result)
        self.assertEqual(work_item(self.root,id)[1]['actual_features'],[])
        before=(self.root/'.specify/baseline/work-items.yaml').read_bytes()
        with patch('sdd_core.gates.run_checks',side_effect=AssertionError('Must not rerun')):
            self.assertEqual(run(self.root,id,plan)['status'],'completed')
        self.assertEqual(before,(self.root/'.specify/baseline/work-items.yaml').read_bytes())

    def test_prepare_and_procedure_replay_no_history_growth_or_new_work(self):
        id=self.enter();plan=self.plan();plan.pop('completion');plan['procedures'].pop('implement')
        self.assertEqual(run(self.root,id,plan)['next_action'],'official_work')
        before=(self.root/'.specify/baseline/work-items.yaml').read_bytes()
        self.assertEqual(run(self.root,id,plan)['next_action'],'official_work')
        self.assertEqual(before,(self.root/'.specify/baseline/work-items.yaml').read_bytes())
        self.assertEqual(len(work_item(self.root,id)[1]['verification']['revisions']),1)

    def test_strict_waits_for_real_hash_approval_and_changed_basis_invalidates(self):
        id=self.enter();plan=self.plan();profile=plan['preparation']['profile']
        profile['risks']['auth']=True;profile['considerations']={name:{'required':False,'reason':'Actual specific scope checked'} for name in ('checklist','analyze','converge')}
        before=(self.root/'.specify/baseline/work-items.yaml').read_bytes()
        result=run(self.root,id,plan);self.assertEqual(result['next_action'],'user_approval',result)
        self.assertEqual(before,(self.root/'.specify/baseline/work-items.yaml').read_bytes())
        hash=result['approval']['approval_hash'];basis=profile['basis'][0].partition('#')[0]
        (self.root/basis).write_text('changed actual basis',encoding='utf-8')
        self.assertEqual(run(self.root,id,plan,confirm=hash)['status'],'blocked')
        self.assertEqual(before,(self.root/'.specify/baseline/work-items.yaml').read_bytes())
        approved=run(self.root,id,plan)['approval']['approval_hash']
        result=run(self.root,id,plan,confirm=approved);self.assertEqual(result['status'],'completed',result)

    def test_same_failure_is_not_reexecuted_then_repair_continues(self):
        id=self.enter();plan=self.plan()
        (self.root/'app.py').write_text('raise SystemExit(1)',encoding='utf-8')
        gate=self.f.command_gate();gate['command']=[sys.executable,'app.py'];gate['id']='actual-failure'
        plan['preparation']['gates']=[gate]
        first=run(self.root,id,plan);self.assertEqual(first['status'],'blocked',first)
        item=work_item(self.root,id)[1];count=len(item['gate_results']['actual-failure'])
        with patch('sdd_core.gates.run_checks',side_effect=AssertionError('No uncorrected retry')):
            second=run(self.root,id,{})
        self.assertEqual(second['error']['code'],'unchanged_failure',second)
        self.assertEqual(len(work_item(self.root,id)[1]['gate_results']['actual-failure']),count)
        (self.root/'app.py').write_text('value = 1',encoding='utf-8')
        self.assertEqual(run(self.root,id,{})['status'],'completed')

    def test_suspended_needs_actual_resume_and_public_contract_matches_cli(self):
        id=self.enter();plan=self.plan();plan.pop('completion');run(self.root,id,plan)
        from sdd_core.work_items import update
        update(self.root,id,'suspended')
        self.assertEqual(run(self.root,id,{})['next_action'],'resume_decision')
        result=run(self.root,id,{'resume':True,'completion':{'findings':[{'assessment':'SAFE','evidence':'Actual resume scope checked'}]}})
        self.assertEqual(result['status'],'completed',result)
        code,out,err=self.invoke('describe');self.assertEqual(code,0,err);self.assertEqual(json.loads(out),describe())

    def test_review_submission_is_bound_to_current_inputs(self):
        id=self.enter();plan=self.plan();gate=self.f.command_gate()
        gate.update(id='semantic-review',kind='review',method='actual current scoped review',paths=['app.py'],evidence=['basis.md'])
        gate.pop('command');plan['preparation']['gates']=[gate]
        first=run(self.root,id,plan);self.assertEqual(first['next_action'],'semantic_review',first)
        review={'status':'PASS','reviewer':'actual reviewer','conclusion':'Scoped current contracts inspected','review_token':first['review_token']}
        (self.root/'app.py').write_text('value = 2',encoding='utf-8')
        stale=run(self.root,id,{'reviews':{'semantic-review':review}})
        self.assertEqual(stale['next_action'],'semantic_review',stale);self.assertNotEqual(stale['review_token'],first['review_token'])
        review['review_token']=stale['review_token']
        self.assertEqual(run(self.root,id,{'reviews':{'semantic-review':review}})['status'],'completed')

    def test_isolated_stays_private_until_semantic_integration_and_native_entry(self):
        import test_workspaces as examples
        from sdd_core import workspaces as ws
        from sdd_core.evidence import content_hash
        sample=examples.WorkspaceTest('test_reviewed_integration_completes_and_retains_published_evidence')
        sample.setUp()
        try:
            completion=sample.prepare()
            with patch('sdd_core.governance.stage',side_effect=RuntimeError('Workspace Core failure')):
                blocked=run(sample.origin,sample.id,{'completion':completion})
            self.assertEqual(blocked['error']['code'],'core_internal_error',blocked)
            private=Path(ws.registry(sample.origin)['items'][sample.id]['workspace'])
            self.assertFalse(work_item(private,sample.id)[1]['governance']['completion_requested'])
            self.assertEqual(work_item(sample.origin,sample.id)[1]['status'],'pending')
            first=run(sample.origin,sample.id,{'completion':completion})
            self.assertEqual(first['next_action'],'semantic_integration',first)
            self.assertEqual(work_item(sample.origin,sample.id)[1]['status'],'pending')
            entry=copy.deepcopy(ws.registry(sample.origin)['items'][sample.id]['agent_entry'])
            adapter={'agent':entry['agent'],'session':entry['session'],'scope':'candidate','checks':entry['checks'],
                     'evidence':['entry.md'],'execution':ws.registry(sample.origin)['items'][sample.id]['execution']}
            second=run(sample.origin,sample.id,{'adapter':adapter,'integration':{'preview':content_hash(first['integration']['preview']),'findings':completion['findings']}})
            self.assertEqual(second['status'],'completed',second)
            self.assertEqual(work_item(sample.origin,sample.id)[1]['status'],'completed')
        finally:sample.doCleanups()

    def test_current_policy_is_composed_by_core_and_changed_required_gate_needs_approval(self):
        from sdd_core.records import read_document
        id=self.enter();plan=self.plan();plan.pop('completion')
        self.assertEqual(run(self.root,id,plan)['status'],'action_required')
        policy=copy.deepcopy(dict(read_document(self.root,'verification.yaml')))
        extra=copy.deepcopy(policy['project']['gates'][0]);extra['id']='additional-required';policy['project']['gates'].append(extra)
        self.assertEqual(self.invoke('verification-policy','--stdin','--apply',data=policy)[0],0)
        self.assertNotEqual(run(self.root,id,{})['next_action'],'user_approval')
        self.assertEqual({g['id'] for g in work_item(self.root,id)[1]['gate_revisions'][-1]['gates']},{'project-tests','additional-required'})
        policy['project']['gates'][0]['command']=[sys.executable,'-c','print("changed approved method")']
        code,out,error=self.invoke('verification-policy','--stdin',data=policy);self.assertEqual(code,0,error)
        self.assertEqual(self.invoke('verification-policy','--stdin','--confirm',json.loads(out)['approval_hash'],data=policy)[0],0)
        preview=run(self.root,id,{})
        self.assertEqual(preview['next_action'],'user_approval',preview)
        accepted=run(self.root,id,{},confirm=preview['approval']['approval_hash'])
        self.assertEqual(accepted['status'],'action_required',accepted)
        self.assertEqual(work_item(self.root,id)[1]['gate_revisions'][-1]['gates'][0]['command'],policy['project']['gates'][0]['command'])

    def test_core_derives_known_gate_scope_and_existing_execution_evidence(self):
        id=self.enter();plan=self.plan()
        plan['preparation']['gates']=[{'id':'derived-check','kind':'command','command':[sys.executable,'-c','print("actual verification")'],
                                      'paths':['app.py'],'rationale':'Actual scoped callback check','evidence_requirement':'Actual command result'}]
        result=run(self.root,id,plan);self.assertEqual(result['status'],'completed',result)
        item=work_item(self.root,id)[1];gate=next(g for g in item['gate_revisions'][-1]['gates'] if g['id']=='derived-check')
        self.assertEqual(gate['targets'],item['declared_features'])
        self.assertTrue((self.root/gate['evidence'][0]).is_file())
        self.assertIn('actual verification',(self.root/gate['evidence'][0]).read_text(encoding='utf-8'))

    def test_actual_assignee_is_recorded_inside_entry_and_map_versions_are_returned(self):
        from sdd_core.work_items import developer_profile
        # A separate fresh fixture removes only its project-local profile, never a real user's.
        from sdd_core.concurrency import local_state_path
        (local_state_path(self.root)/'developer-profile.json').unlink(missing_ok=True)
        if developer_profile(self.root) is not None:
            self.fail('Fixture profile path contract changed')
        from test_verification_profiles import A
        code,out,error=self.invoke('develop-enter',A,'--agent','codex','--assignee','실제 담당자','--stdin',data={'objective':'Actual requested callback'})
        self.assertEqual(code,0,error);result=json.loads(out)
        self.assertEqual(developer_profile(self.root)['name'],'실제 담당자')
        self.assertEqual(result['next_action'],'semantic_assessment')
        self.assertIn('source_map_versions',result['features'][0])

    def test_scope_approval_is_owned_by_core_and_requires_new_semantic_classification(self):
        from test_lifecycle_gates import A,B
        analysis=copy.deepcopy(self.f.analysis);analysis['features'][B]=copy.deepcopy(analysis['features'][A]);analysis['features'][B]['discovery']['candidate']='b'
        self.assertEqual(self.invoke('analysis-record','--stdin',data=analysis)[0],0)
        id=self.enter();plan=self.plan();plan.pop('completion');run(self.root,id,plan)
        change={'scope':{'features':[B],'reason':'Actual second Feature consumer impact'}}
        preview=run(self.root,id,change);self.assertEqual(preview['next_action'],'user_approval',preview)
        self.assertEqual(work_item(self.root,id)[1]['declared_features'],[A])
        result=run(self.root,id,change,confirm=preview['approval']['approval_hash'])
        self.assertEqual(result['next_action'],'semantic_assessment',result)
        self.assertEqual(work_item(self.root,id)[1]['declared_features'],[A,B])
        self.assertEqual(run(self.root,id,{})['next_action'],'semantic_assessment')

    def test_pending_isolated_discovery_binds_confirmed_scope_without_another_work(self):
        import io,os
        import test_workspaces as examples
        from sdd_core import workspaces as ws
        from test_lifecycle_gates import A
        sample=examples.WorkspaceTest('test_reviewed_integration_completes_and_retains_published_evidence');sample.setUp()
        try:
            with patch('sys.stdin',io.StringIO('{}')):code,out,error=sample.f.cli('develop-enter','--discovery','--agent','codex','--stdin')
            self.assertEqual(code,0,error);entry=json.loads(out);id=entry['work_item'];private=Path(entry['root'])
            (private/'proof.md').write_text('Simulated adapter observations for Core fixture only; not native evidence',encoding='utf-8')
            session=os.environ.get('CODEX_THREAD_ID','fixture')
            adapter={'agent':'codex','session':session,'scope':'workspace','evidence':['proof.md'],
                     'checks':{key:True for key in ('same_session','absolute_edit_target','command_cwd','sandbox_access','origin_write_guard','hook_origin_link')},
                     'execution':{'external_resources':'none','ports':'dynamic','relocatable':True}}
            first=run(sample.origin,id,{'adapter':adapter});self.assertEqual(first['next_action'],'official_work',first)
            second=run(sample.origin,id,{'session':session,'scope':{'features':[A],'reason':'Actual confirmed existing Feature selected after discovery'}})
            self.assertEqual(second['next_action'],'semantic_assessment',second)
            self.assertEqual(work_item(private,id)[1]['declared_features'],[A]);self.assertEqual(work_item(sample.origin,id)[1]['declared_features'],[])
        finally:sample.doCleanups()

    def test_missing_policy_is_semantic_boundary_and_policy_replay_keeps_profile_approval(self):
        from sdd_core.records import read_document,write_document
        from sdd_core.verification import empty_registry
        id=self.enter();plan=self.plan();policy=copy.deepcopy(dict(read_document(self.root,'verification.yaml')))
        write_document(self.root,'verification.yaml',empty_registry())
        self.assertEqual(run(self.root,id,plan)['next_action'],'semantic_verification_policy')
        plan['policy']=policy;profile=plan['preparation']['profile'];profile['risks']['auth']=True
        profile['considerations']={name:{'required':False,'reason':'Specific current contract checked'} for name in ('checklist','analyze','converge')}
        preview=run(self.root,id,plan);self.assertEqual(preview['next_action'],'user_approval',preview)
        self.assertEqual(run(self.root,id,plan,confirm=preview['approval']['approval_hash'])['status'],'completed')

    def test_current_critical_unknown_blocks_before_deterministic_commands(self):
        from test_lifecycle_gates import A
        id=self.enter();plan=self.plan();plan.pop('completion');run(self.root,id,plan)
        analysis=copy.deepcopy(self.f.analysis);analysis['features'][A]['dependencies']=[{'assessment':'UNKNOWN','evidence':'Actual critical consumer not established','critical':True}]
        self.assertEqual(self.invoke('analysis-record','--stdin',data=analysis)[0],0)
        before=(self.root/'.specify/baseline/work-items.yaml').read_bytes()
        with patch('sdd_core.gates.run_checks',side_effect=AssertionError('Must block before execution')):
            result=run(self.root,id,{'completion':{'findings':[{'assessment':'SAFE','evidence':'Caller assertion does not override current critical unknown'}]}})
        self.assertEqual(result['status'],'blocked',result)
        self.assertEqual(before,(self.root/'.specify/baseline/work-items.yaml').read_bytes())

    def test_core_fault_is_reported_without_false_completion_or_terminal_failure(self):
        id=self.enter();plan=self.plan()
        with patch('sdd_core.governance.stage',side_effect=RuntimeError('Actual simulated Core defect')):
            result=run(self.root,id,plan)
        self.assertEqual(result['error']['code'],'core_internal_error',result)
        self.assertNotIn(work_item(self.root,id)[1]['status'],('completed','failed'))
        self.assertFalse(work_item(self.root,id)[1]['governance']['completion_requested'])
