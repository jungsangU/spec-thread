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

    def test_basis_prose_and_empty_files_still_block_without_running_checks(self):
        id=self.enter();plan=self.plan()
        (self.root/'empty.txt').write_text('',encoding='utf-8')
        before=(self.root/'.specify/baseline/work-items.yaml').read_bytes()
        for basis in ('app.py implementation explanation','empty.txt'):
            with self.subTest(basis=basis):
                plan['preparation']['profile']['basis']=[basis]
                with patch('sdd_core.gates.run_checks',side_effect=AssertionError('Invalid basis must not execute checks')):
                    result=run(self.root,id,plan)
                    self.assertEqual(result['status'],'blocked',result)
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
            session=ws.registry(sample.origin)['items'][sample.id]['agent_entry']['session']
            with patch('sdd_core.governance.stage',side_effect=RuntimeError('Workspace Core failure')):
                blocked=run(sample.origin,sample.id,{'completion':completion,'session':session})
            self.assertEqual(blocked['error']['code'],'core_internal_error',blocked)
            private=Path(ws.registry(sample.origin)['items'][sample.id]['workspace'])
            self.assertFalse(work_item(private,sample.id)[1]['governance']['completion_requested'])
            self.assertEqual(work_item(sample.origin,sample.id)[1]['status'],'pending')
            first=run(sample.origin,sample.id,{'completion':completion,'session':session})
            self.assertEqual(first['next_action'],'semantic_integration',first)
            self.assertEqual(work_item(sample.origin,sample.id)[1]['status'],'pending')
            entry=copy.deepcopy(ws.registry(sample.origin)['items'][sample.id]['agent_entry'])
            adapter={'agent':entry['agent'],'session':entry['session'],'scope':'candidate','checks':entry['checks'],
                     'evidence':['entry.md'],'execution':ws.registry(sample.origin)['items'][sample.id]['execution']}
            second=run(sample.origin,sample.id,{'adapter':adapter,'session':session,'integration':{'preview':content_hash(first['integration']['preview']),'findings':completion['findings']}})
            self.assertEqual(second['status'],'completed',second)
            self.assertEqual(work_item(sample.origin,sample.id)[1]['status'],'completed')
            self.assertTrue(second['verification']['available'],second)
            self.assertEqual(second['verification']['basis'],'recorded_completion')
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

    def test_public_entry_contract_provides_valid_input_without_internal_reads(self):
        from test_lifecycle_gates import A
        code,out,error=self.invoke('describe','develop-enter');self.assertEqual(code,0,error)
        contract=json.loads(out);self.assertIn('JSON file path',contract['options']['--context'])
        code,out,error=self.invoke('develop-enter',A,'--agent','codex','--stdin',data=contract['example'])
        self.assertEqual(code,0,error);self.assertEqual(json.loads(out)['next_action'],'semantic_assessment')
        self.assertIsInstance(describe()['input']['completion']['findings'],list)
        code,out,error=self.invoke('develop-enter',A,'--agent','codex','--stdin',data={'request':'Unknown alias'})
        self.assertEqual(code,1);self.assertIn('describe develop-enter',error)

    def test_missing_risk_and_wrong_findings_explain_shape_without_defaulting(self):
        id=self.enter();plan=self.plan();plan['preparation']['profile']['risks'].pop('auth')
        result=run(self.root,id,plan)
        self.assertEqual(result['status'],'blocked');self.assertIn("missing=['auth']",result['error']['reason'])
        self.assertEqual(work_item(self.root,id)[1].get('verification',{}).get('revisions',[]),[])
        plan=self.plan();plan['completion']['findings']='A prose conclusion is not an array'
        result=run(self.root,id,plan);self.assertEqual(result['status'],'blocked');self.assertIn('"assessment"',result['error']['reason'])

    def test_changed_analysis_yields_scoped_context_and_requires_real_resubmission(self):
        from sdd_core.records import read_document
        id=self.enter();plan=self.plan();plan.pop('completion');run(self.root,id,plan)
        (self.root/'specs/a/spec.md').write_text('# Existing contract\nActual changed input requiring semantic review\n',encoding='utf-8')
        before=(self.root/'.specify/baseline/features.yaml').read_bytes()
        with patch('sdd_core.governance.stage') as stage:
            result=run(self.root,id,{})
            self.assertEqual(result['next_action'],'semantic_analysis_recheck',result)
            self.assertIn('specs/a/spec.md',result['analysis']['changed_refs'])
            self.assertEqual(before,(self.root/'.specify/baseline/features.yaml').read_bytes());stage.assert_not_called()
        actual=copy.deepcopy(self.f.analysis)
        result=run(self.root,id,{'analysis':actual,'completion':{'findings':[{'assessment':'SAFE','evidence':'Actually reassessed unchanged intent and current contract input'}]}})
        self.assertEqual(result['status'],'completed',result)
        self.assertNotEqual(before,(self.root/'.specify/baseline/features.yaml').read_bytes())

    def test_analysis_recheck_cannot_bypass_critical_unknown_or_incomplete_global_reports(self):
        from test_lifecycle_gates import A
        id=self.enter();plan=self.plan();plan.pop('completion');run(self.root,id,plan)
        actual=copy.deepcopy(self.f.analysis);actual['features'][A]['dependencies'][0].update(assessment='UNKNOWN',critical=True)
        with patch('sdd_core.governance.stage') as stage:
            result=run(self.root,id,{'analysis':actual})
            self.assertEqual(result['status'],'blocked',result);self.assertIn('UNKNOWN',result['error']['reason']);stage.assert_not_called()
        actual=copy.deepcopy(self.f.analysis);actual.update(status='complete',unanalysed=[])
        result=run(self.root,id,{'analysis':actual})
        self.assertEqual(result['status'],'blocked',result)
        self.assertNotEqual(work_item(self.root,id)[1]['status'],'completed')

    def test_final_task_markers_are_recorded_before_completion_without_extra_command_run(self):
        from sdd_core.evidence import verify_evidence
        id=self.enter();plan=self.plan()
        (self.root/'specs/a/tasks.md').write_text('- [x] T001 actual completed scoped change\n',encoding='utf-8')
        with patch('sdd_core.analysis.recheck_context',side_effect=AssertionError('No extra scan on a valid run')):
            self.assertEqual(run(self.root,id,plan)['status'],'completed')
        item=work_item(self.root,id)[1]
        saved=item['verification']['steps']['tasks'][-1]['evidence']
        self.assertEqual(saved,verify_evidence(self.root,list(saved)))
        runs=sum(bool(row.get('execution')) for rows in item['gate_results'].values() for row in rows)
        self.assertEqual(runs,1)
        self.assertEqual(run(self.root,id,{})['status'],'completed')

    def combined_change(self):
        id=self.enter();plan=self.plan()
        profile=plan['preparation']['profile']
        profile['basis']=['app.py','specs/a/spec.md'];profile['risks']['contract_changed']=True
        profile['conditions']={'spec_changed':True}
        plan['procedures']['specify']={'status':'done','conclusion':'Actual revised local requirement reviewed','evidence':['specs/a/spec.md']}
        first=run(self.root,id,{'preparation':plan['preparation']})
        self.assertEqual(first['next_action'],'official_work',first)
        (self.root/'app.py').write_text('value = 1\n# actual bounded implementation revision\n',encoding='utf-8')
        (self.root/'specs/a/spec.md').write_text('# Revised scoped requirement\nActual intent assessed\n',encoding='utf-8')
        (self.root/'specs/a/tasks.md').write_text('- [x] T001 actually completed scoped work\n',encoding='utf-8')
        plan['analysis']=copy.deepcopy(self.f.analysis)
        return id,plan

    def test_one_recheck_response_lists_all_known_needs_and_one_submission_finishes(self):
        id,plan=self.combined_change()
        before=(self.root/'.specify/baseline/work-items.yaml').read_bytes()
        result=run(self.root,id,{'procedures':plan['procedures'],'completion':plan['completion']})
        self.assertEqual(result['next_action'],'semantic_analysis_recheck',result)
        self.assertEqual(set(result['required_input']),{'analysis','preparation.profile','procedures','completion'})
        self.assertIn('app.py',result['submission']['changed_profile_refs'])
        self.assertIn('implement',result['submission']['missing_procedures'])
        self.assertEqual(before,(self.root/'.specify/baseline/work-items.yaml').read_bytes())
        code,out,error=self.invoke('develop-run',id,'--stdin',data=plan)
        self.assertEqual(code,0,error);self.assertEqual(json.loads(out)['status'],'completed',out)
        item=work_item(self.root,id)[1]
        self.assertEqual(sum(bool(r.get('execution')) for rows in item['gate_results'].values() for r in rows),1)

    def test_combined_inputs_do_not_infer_strict_consent_or_reuse_stale_approval(self):
        id,plan=self.combined_change();profile=plan['preparation']['profile'];profile['risks']['auth']=True
        profile['considerations']={key:{'required':False,'reason':'Actual independent existing contract reviewed'} for key in ('checklist','analyze','converge')}
        with patch('sdd_core.governance.stage') as stage:
            preview=run(self.root,id,plan)
            self.assertEqual(preview['next_action'],'user_approval',preview);stage.assert_not_called()
        (self.root/'app.py').write_text('value = 1\n# changed after concrete approval preview\n',encoding='utf-8')
        rejected=run(self.root,id,plan,confirm=preview['approval']['approval_hash'])
        self.assertEqual(rejected['status'],'blocked',rejected)
        fresh=run(self.root,id,plan);self.assertEqual(fresh['next_action'],'user_approval',fresh)
        accepted=run(self.root,id,plan,confirm=fresh['approval']['approval_hash'])
        self.assertEqual(accepted['status'],'completed',accepted)

    def test_explicit_completion_evidence_shape_fails_before_any_test_execution(self):
        id=self.enter();plan=self.plan()
        for value in (['app.py'],[],[{}],[{'ref':'../outside'}]):
            plan['completion']['evidence']=value
            with patch('sdd_core.governance.stage') as stage:
                result=run(self.root,id,plan)
                self.assertEqual(result['status'],'blocked',result);stage.assert_not_called()
            self.assertNotEqual(work_item(self.root,id)[1]['status'],'completed')
        plan['completion'].pop('evidence')
        self.assertEqual(run(self.root,id,plan)['status'],'completed')

    def test_session_git_fact_uses_one_readonly_probe_and_does_not_change_settings(self):
        from sdd_core.development import git_context
        from types import SimpleNamespace
        with patch('subprocess.run',return_value=SimpleNamespace(returncode=128,stdout='')) as probe:
            self.assertEqual(git_context(self.root),{'available':False})
            self.assertEqual(probe.call_count,1)
            self.assertEqual(probe.call_args.args[0],['git','rev-parse','--is-inside-work-tree'])
        self.assertEqual(describe()['input']['completion']['evidence'][0].keys(),{'ref'})
        self.assertEqual(describe()['topics'],['develop-enter','develop-run','analysis-record'])

    def test_entry_contract_matches_full_profile_and_retains_optional_and_policy_routes(self):
        from test_lifecycle_gates import A
        from sdd_core.records import write_document
        from sdd_core.verification import empty_registry
        code,out,error=self.invoke('develop-enter',A,'--agent','codex','--stdin',data={'objective':'Actual scoped request'})
        self.assertEqual(code,0,error);entry=json.loads(out)
        self.assertEqual(entry['input_contract']['preparation']['profile'],describe()['input']['preparation']['profile'])
        contract=entry['input_contract']['preparation']['profile']
        self.assertEqual(contract['basis'],['app.py'])
        self.assertIn('files must exist and be nonempty',entry['contract_notes']['basis_contract'])
        self.assertIn('never basis',entry['contract_notes']['basis_contract'])
        self.assertIn('reviews',entry['contract_notes']['optional_fields'])
        self.assertIn('gates',entry['contract_notes']['optional_fields'][0])
        self.assertEqual(entry['contract_notes']['full_contract'],'describe develop-run')
        self.assertLess(len(json.dumps(entry['input_contract'])),len(json.dumps(describe()['input'])))
        write_document(self.root,'verification.yaml',empty_registry())
        from sdd_core.development import entry_contract
        missing=entry_contract(self.root)
        self.assertIn('policy',missing['required_input']);self.assertEqual(missing['input_contract']['policy'],describe()['input']['policy'])

    def test_completion_response_keeps_stderr_proof_and_never_claims_current_revalidation(self):
        id=self.enter();plan=self.plan()
        result=run(self.root,id,plan);self.assertEqual(result['status'],'completed',result)
        report=result['verification'];self.assertTrue(report['available'])
        self.assertEqual(report['basis'],'recorded_completion');self.assertFalse(report['current_inputs_rechecked'])
        item=work_item(self.root,id)[1];stored=item['gate_results']['project-tests'][-1]
        gate=next(g for g in report['gates'] if g['id']=='project-tests')
        self.assertEqual(gate['evidence'],stored['evidence']);self.assertEqual(gate['execution']['exit_code'],0)
        self.assertEqual(gate['execution'].get('stderr',''),stored['execution']['stderr'])
        self.assertEqual(gate['execution_records'],1)
        before=(self.root/'.specify/baseline/work-items.yaml').read_bytes()
        (self.root/'app.py').write_text('value = 999\n',encoding='utf-8')
        with patch('sdd_core.governance.stage',side_effect=AssertionError('Terminal Work must not rerun tests')):
            replay=run(self.root,id,{})
        self.assertFalse(replay['verification']['current_inputs_rechecked'])
        self.assertEqual(before,(self.root/'.specify/baseline/work-items.yaml').read_bytes())

    def test_unknown_stdout_requires_original_review_and_stderr_warning_is_verbatim(self):
        id=self.enter();plan=self.plan()
        plan['preparation']['gates']=[{'id':'diagnostics','kind':'command','rationale':'Actual scoped diagnostic command',
            'paths':['app.py'],'command':[sys.executable,'-c','import sys; print("未知の注意事項"); print("WARNING: actual diagnostic", file=sys.stderr)'],
            'evidence_requirement':'Actual command log'}]
        result=run(self.root,id,plan);self.assertEqual(result['status'],'completed',result)
        report=result['verification'];self.assertTrue(report['original_output_required'])
        gate=next(g for g in report['gates'] if g['id']=='diagnostics')
        self.assertTrue(gate['original_output_required']);self.assertIn('WARNING: actual diagnostic',gate['execution']['stderr'])
        stored=work_item(self.root,id)[1]['gate_results']['diagnostics'][-1]
        self.assertIn('未知の注意事項',stored['execution']['stdout'])
        code,out,error=self.invoke('query','--work',id,'--history')
        self.assertEqual(code,0,error);self.assertIn('未知の注意事項',out)

    def test_missing_old_proof_and_summary_errors_require_detail_without_reopening(self):
        from sdd_core.development import completion_report
        id=self.enter();run(self.root,id,self.plan())
        item=copy.deepcopy(work_item(self.root,id)[1]);item['gate_results']={}
        with patch('sdd_core.gates.work_item',return_value=({},item)):
            report=completion_report(self.root,id)
        self.assertFalse(report['available']);self.assertTrue(report['original_output_required'])
        with patch('sdd_core.development.completion_report',side_effect=ValueError('Original proof unavailable')):
            result=run(self.root,id,{})
        self.assertEqual(result['status'],'completed');self.assertFalse(result['verification']['available'])
        self.assertTrue(result['verification']['original_output_required'])

    def test_failed_gate_keeps_full_diagnostics_and_cannot_get_completion_summary(self):
        id=self.enter();plan=self.plan()
        plan['preparation']['gates']=[{'id':'actual-failure','kind':'command','rationale':'Verify actual failure reporting',
            'paths':['app.py'],'command':[sys.executable,'-c','import sys; print("unabridged output"); print("actual stderr failure",file=sys.stderr); sys.exit(1)'],
            'evidence_requirement':'Actual failure log'}]
        result=run(self.root,id,plan)
        self.assertEqual(result['status'],'blocked',result);self.assertNotIn('verification',result)
        execution=result['error']['execution']
        self.assertEqual(execution['exit_code'],1)
        self.assertIn('unabridged output',execution['stdout']);self.assertIn('actual stderr failure',execution['stderr'])
        self.assertNotEqual(work_item(self.root,id)[1]['status'],'completed')
