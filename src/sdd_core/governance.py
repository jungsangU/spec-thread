"""Continuous deterministic governance over existing Work Items; no scheduler/LLM."""
from copy import deepcopy
import os
from pathlib import Path

from .baseline import mapping, validate_work_item, read_records
from .evidence import content_hash, planned_inputs, verify_evidence, input_files, current_result, tracked_paths, environment_fingerprint
from .records import read_document, write_document, staged_work
from . import development, verification, workspaces
from .gates import work_item, work_item_read, latest_revision, execute_gate, require_gates
from .version_sync import require_project

ORDER=('discovery','specify','clarify','plan','tasks','checklist','implement','analyze','converge')


def describe(command='develop-run'):
    if command=='develop-enter':
        return {'command':'develop-enter FEATURE_UUID ... --agent codex|claude --stdin',
                'purpose':'Create one scoped Work after existing preflight; no implementation or approval inferred.',
                'input':{key:'optional nonblank string; omit unknown facts' for key in ('background','objective','requirements','constraints')},
                'example':{'objective':'Actual user-requested change'},
                'options':{'--context':'JSON file path, not request text; --stdin avoids transport files','--assignee':'actual user name only'},
                'results':{'pending':'use returned work_item and next_action','BLOCKED':'actual missing assignee or current preflight blocker'},
                'errors':{'invalid_input':'Use a JSON object with the documented string fields; never guess aliases'}}
    if command=='analysis-record':
        return {'command':'analysis-record --stdin (or develop-run analysis input)',
                'input':{'status':'existing not_started|partial|complete contract','unanalysed':['actual remaining scope'],
                         'paths':['actual assessed input paths'],'evidence':['actual supporting references'],
                         'features':{'FEATURE_UUID':{'discovery':'actual existing Discovery checks','dependencies':'actual SAFE|UNKNOWN|CONFLICT findings'}}},
                'constraints':['No automatic hash refresh or READY/PASS','complete still requires every active Feature report','Preserve actual unanalysed scope; no downgrade to bypass checks']}
    return {'command':'develop-run WORK_ID --stdin [--confirm HASH]',
            'purpose':'Run all ready deterministic governance; return only for actual agent/user work.',
            'basis_contract':'Nonempty actual project-relative evidence file references, optionally path#section; files must exist and be nonempty. Put prose in reason/findings, never basis; app.py is illustrative, use inspected project files.',
            'input':{'preparation':{'profile':{'reason':'semantic classification','basis':['app.py'],
                        'findings':[{'assessment':'SAFE|UNKNOWN|CONFLICT','evidence':'actual reasoning'}],
                        'risks':{name:'required boolean' for name in verification.RISKS},
                        'profile':'optional chosen profile; Core enforces risk floor and monotonicity','uncertain':'optional actual important uncertainty boolean',
                        'additional_steps':'optional actual extra required official steps',
                        'conditions':{key:'optional boolean' for key in ('spec_changed','clarify','discovery')},
                        'considerations':{key:{'required':'boolean','reason':'actual semantic basis'} for key in ('checklist','analyze','converge')}},
                        'gates':[{'id':'additional check ID','kind':'command|review','rationale':'actual requirement coverage',
                                  'command':'actual argv for command','method':'actual method for review',
                                  'paths':['actual input files'],'evidence_requirement':'actual evidence sufficiency',
                                  'evidence':'optional actual command report refs; required review refs',
                                  'targets':'optional; Core uses authorized Work scope','required':'optional; default true',
                                  'required_for':'optional; default verify/complete','test_level':'optional L1..L4 with test_reason',
                                  'dependency_paths':'optional actual dependencies','environment_paths':'optional config/data files',
                                  'environment_variables':'optional names only; values are not persisted'}]},
                     'procedures':{'STEP':{'status':'done|reused','conclusion':'actual conclusion','evidence':['existing file'],
                                           'paths':'required for official reviews','source':'required for recorded review reuse'}},
                     'reviews':{'GATE_ID':{'status':'PASS|FAIL|UNKNOWN|NOT_RUN','reviewer':'actual reviewer','conclusion':'actual review','review_token':'current token returned by semantic_review'}},
                     'completion':{'findings':[{'assessment':'SAFE|UNKNOWN|CONFLICT','evidence':'actual impact conclusion','critical':'optional boolean; critical UNKNOWN and CONFLICT block'}],'actual_features':'optional subset',
                                   'development_context':'optional material logic/outcome',
                                   'evidence':[{'ref':'optional explicit project-relative evidence reference; omit evidence to use actual Core Gate reports'}]},
                     'source_changes':'optional existing Source Map CAS deltas',
                     'analysis':'optional actual rechecked analysis-record plan; see describe analysis-record',
                     'scope':{'features':'actual initial/additional confirmed UUIDs','reason':'actual scope/contract impact'},
                     'policy':{'schema_version':1,'status':'configured','reason':'actual project verification basis','basis':['existing evidence'],
                               'project':{'gates':'actual templates: Gate fields above plus profiles/mandatory; targets may be $scope'},'features':'Feature UUID to gate templates'},
                     'adapter':'optional actual same-session Workspace entry proof',
                     'integration':'optional existing reviewed preview hash/findings/resolutions',
                     'resume':'true only to resume intentionally suspended work','session':'actual native session ID when the host does not supply its environment ID'},
            'topics':['develop-enter','develop-run','analysis-record'],
            'submission':'Combine all currently verified analysis/preparation/procedures/completion in one object. No automatic facts or deferred-payload storage. Approvals and current review tokens remain separate boundaries.',
            'risk_rule':'Every named risk requires an actual boolean judgment; never fill unassessed values with false.',
            'results':{'completed':'report actual completion','action_required':'perform next_action with required_input',
                       'blocked':'repair the supplied error; safety rules remain binding'},
            'errors':{'invalid_input':{'retry':'correct input; no blind retry'},
                      'governance_blocked':{'retry':'after correcting the stated input/evidence/environment'},
                      'unchanged_failure':{'retry':'only after correction or explicit diagnostic --force on legacy gate-run'},
                      'core_internal_error':{'retry':'diagnose the stated Core fault using public details, then only relevant internals if needed'}},
            'constraints':['No invented approval/PASS','No new Work ID for session change','No automatic Git/model/session control']}


def respond(identifier, action, required=None, **extra):
    value={'status':'action_required','work_item':identifier,'next_action':action,
           'required_input':required or [],**extra}
    return value


def semantic_request(root, identifier, action, payload, *, analysis=None, **extra):
    """Collect currently knowable semantic needs; never guess or persist answers."""
    _,item=work_item_read(root,identifier)
    revisions=item.get('verification',{}).get('revisions',[])
    steps=item.get('verification',{}).get('steps',{})
    needs=[];changed=[]
    if analysis is not None:needs.append('analysis')
    if not revisions:
        needs.append('preparation.profile')
    else:
        profile=verification.profile_record(item)
        for ref,old in profile['basis'].items():
            try:
                if verify_evidence(root,[ref])[ref]!=old:changed.append(ref)
            except (OSError,ValueError):changed.append(ref)
        if changed or set(profile['scope'])!=set(item['declared_features']+item['actual_features']):needs.append('preparation.profile')
    obligations=set(revisions[-1]['required_steps']) if revisions else set()
    if item.get('gate_revisions'):
        obligations.update(g['official_step'] for g in item['gate_revisions'][-1]['gates'] if g.get('required') and g.get('official_step'))
    missing=[step for step in ORDER if step in obligations and
             not steps.get(step)]
    stale=[]
    for step in obligations-set(missing):
        evidence=steps[step][-1]['evidence']
        try:
            if verify_evidence(root,list(evidence))!=evidence:stale.append(step)
        except (OSError,ValueError):stale.append(step)
    submitted=[name for name in ('preparation','procedures','completion','source_changes') if name in payload]
    if missing or stale or 'procedures' in submitted:needs.append('procedures')
    if 'completion' in submitted:needs.append('completion')
    return respond(identifier,action,needs,
                   submission={'combine':True,'resubmit_fields':submitted,'missing_procedures':missing,'stale_procedures':sorted(stale),
                               'changed_profile_refs':changed,
                               'instruction':'After actual review send CURRENT facts together. No pending payload is stored; completed valid phases survive. Do not echo stale reviews/approvals or invent completed work.'},
                   **({'analysis':analysis} if analysis is not None else {}),**extra)


def signature(root, identifier, plan):
    _,item=work_item_read(root,identifier)
    refs=set(plan['profile'].get('basis',[]))
    for row in plan.get('procedures',{}).values():refs.update(row.get('evidence',[]))
    paths=sorted({ref.partition('#')[0] for ref in refs})
    return content_hash({'plan':plan,'scope':item['declared_features'],
                         'inputs':planned_inputs(root,paths) if paths else {},
                         'policy':read_document(root,'verification.yaml'),'features':read_document(root,'features.yaml')})


def prepared(root, identifier, token):
    _,item=work_item_read(root,identifier)
    receipt=item.get('governance',{}).get('preparation',{})
    return (receipt.get('signature')==token and item.get('verification',{}).get('revisions') and
            receipt.get('profile')==item['verification']['revisions'][-1]['hash'] and
            item.get('gate_revisions') and receipt.get('gates')==item['gate_revisions'][-1]['hash'])


def scope_change(root, identifier, plan, confirm):
    from .analysis import develop_check
    from .work_items import expand_scope
    mapping(plan,'scope')
    if set(plan)!={'features','reason'}:raise ValueError('Scope needs actual features and reason')
    features=plan['features']
    if not isinstance(features,list) or not features or any(not isinstance(value,str) for value in features):raise ValueError('Confirmed Feature UUIDs are required')
    if not isinstance(plan['reason'],str) or not plan['reason'].strip():raise ValueError('Actual scope reason is required')
    _,item=work_item_read(root,identifier)
    if item.get('discovery_pending') and not item['declared_features']:
        workspaces.bind_discovery(root,identifier,features,plan['reason'])
        return respond(identifier,'semantic_assessment',['preparation.profile for confirmed Discovery scope'])
    if set(features)<=set(item['declared_features']):return None
    develop_check(root,features)
    preview={'work_item':identifier,'record':content_hash(item),'features':features,'reason':plan['reason'],
             'feature_state':content_hash(read_records(root,'features.yaml','features'))}
    token=content_hash(preview)
    if confirm is None:return respond(identifier,'user_approval',['actual approval of the expanded scope'],approval={**preview,'approval_hash':token})
    if confirm!=token:raise ValueError('Scope approval target changed')
    expand_scope(root,identifier,features,plan['reason'])
    return respond(identifier,'semantic_assessment',['preparation.profile for expanded scope'])


def ensure_policy(root, identifier, confirm=None):
    """Absorb deterministic policy additions/updates without another Agent glue step."""
    from .gates import prepare_gate_plan,register_gates
    from .office import active_role
    with staged_work(root) as state:
        _,item=work_item_read(root,identifier)
        profile=verification.profile_record(item)
        if verify_evidence(root,list(profile['basis']))!=profile['basis']:
            return respond(identifier,'semantic_assessment',['updated preparation.profile'],reason='Classification evidence changed; do not silently refresh approved meaning.')
        expected={gate['id']:gate for _,gate in verification.templates(root,item)}
        previous=item.get('gate_revisions',[])
        old=previous[-1]['gates'] if previous else []
        combined=[*expected.values(),*[gate for gate in old if gate['id'] not in expected]]
        if previous and {gate['id']:gate for gate in old}=={gate['id']:gate for gate in combined}:return None
        preview=prepare_gate_plan(root,identifier,{'reason':'Apply current approved verification policy','basis':list(profile['basis']),'gates':[gate for gate in combined if gate['id'] not in expected]},compose_policy=True)
        token=content_hash(preview)
        if confirm is not None and confirm!=token:raise ValueError('Gate policy approval target changed')
        if preview['approval_required'] and confirm is None and not active_role(root,'ceo'):
            return respond(identifier,'user_approval',['actual approval of current Gate changes'],approval={**preview,'approval_hash':token})
        register_gates(root,identifier,preview);state['commit']=True
    return None


def record_procedures(root, identifier, plans):
    mapping(plans,'procedures')
    if set(plans)-set(ORDER):raise ValueError('Unknown procedure; use describe for accepted official steps')
    with staged_work(root) as state:
        for name in ORDER:
            if name not in plans:continue
            _,item=work_item_read(root,identifier);history=item.get('verification',{}).get('steps',{}).get(name,[])
            previous=deepcopy(history[-1]) if history else None
            verification.record_step(root,identifier,name,mapping(plans[name],'procedure'))
            doc,item=work_item(root,identifier);history=item['verification']['steps'][name]
            comparable=lambda row:{key:value for key,value in row.items() if key!='recorded_at'}
            if previous is not None and comparable(history[-1])==comparable(previous):
                history.pop();write_document(root,'work-items.yaml',doc)
        state['commit']=True


def observe_core(root, identifier, status, action, gate=None, phase=None):
    """Actual Core Work progress only; never impersonate a native tool/session."""
    try:
        from specthread_monitor.project_events import configured_agent,record
        ref=workspaces.reference(root);origin=Path(ref['origin']) if ref else root
        agent=configured_agent(origin)
        if agent:
            record(origin,agent,{'cwd':str(origin),'hook_event_name':'CoreObservation',
                                'core_event':{key:value for key,value in {'work':identifier,'gate':gate,'phase':phase,'status':status,'action':action}.items() if value is not None}})
    except Exception:pass


def stage(root, identifier, phase, reviews):
    _,item=work_item_read(root,identifier);revision=latest_revision(root,item)
    for gate in revision['gates']:
        if not gate['required'] or not any(('develop','verify','complete').index(p)<=('develop','verify','complete').index(phase) for p in gate['required_for']):continue
        _,item=work_item_read(root,identifier);runs=item.get('gate_results',{}).get(gate['id'],[])
        if current_result(root,runs[-1] if runs else None,{**gate,'revision':revision['hash']})=='PASS':continue
        if gate['kind']=='review':
            token=content_hash({'work':identifier,'definition':{**gate,'revision':revision['hash']},
                                'inputs':input_files(root,tracked_paths(gate)),
                                'environment':environment_fingerprint(root,gate)})
            review=reviews.get(gate['id'])
            if not isinstance(review,dict) or review.get('review_token')!=token:
                return respond(identifier,'semantic_review',[gate['id']],review_token=token,
                               gate={key:gate[key] for key in ('id','method','targets','paths','evidence') if key in gate})
        observe_core(root,identifier,'checking','gate_evaluation',gate['id'],phase)
        result=execute_gate(root,identifier,gate['id'],reviews.get(gate['id']),avoid_unchanged_failure=True)
        observe_core(root,identifier,result['status'],'gate_'+result.get('action','review_recorded' if gate['kind']=='review' else 'execute'),gate['id'],phase)
        if result['status']!='PASS':
            return {'status':'blocked','work_item':identifier,'next_action':'repair',
                    'error':{'code':'unchanged_failure' if result.get('action')=='blocked_unchanged_failure' else 'verification_failed',
                             'gate':gate['id'],'status':result['status'],'reason':result.get('error') or result.get('review',{}).get('conclusion'),
                             'execution':result.get('execution'),'retryable_after_change':True},
                    'constraints':['Mandatory verification remains blocked; preserve files and unaffected PASS.']}
    return None


def retain_completion(root, identifier, plan):
    mapping(plan,'completion')
    if set(plan)-{'findings','actual_features','development_context','evidence'}:raise ValueError('Unknown completion field')
    if 'evidence' in plan:development.completion_evidence(root,plan['evidence'])
    from .work_items import check_findings
    check_findings(plan.get('findings'))
    if not plan.get('findings'):raise ValueError('Actual completion findings are required')
    with staged_work(root) as state:
        doc,item=work_item(root,identifier,editable=True)
        item['actual_features']=plan.get('actual_features',item['declared_features'])
        for key in ('findings','development_context'):
            if key in plan:item[key]=plan[key]
        if set(item['actual_features'])-set(item['declared_features']):raise ValueError('Completion scope exceeds authorized scope')
        validate_work_item(root,item,{row['id'] for row in read_records(root,'features.yaml','features')},
                           {row['id'] for row in read_records(root,'work-items.yaml','work_items')})
        item.setdefault('governance',{})['completion_requested']=True
        if 'evidence' in plan:item['governance']['completion_evidence']=plan['evidence']
        else:item['governance'].pop('completion_evidence',None)
        write_document(root,'work-items.yaml',doc);state['commit']=True


def _run(root, identifier, payload, confirm=None):
    mapping(payload,'governance input')
    if set(payload)-{'preparation','procedures','reviews','completion','source_changes','adapter','integration','resume','session','scope','policy','analysis'}:
        raise ValueError('Unknown governance input; use describe')
    if 'resume' in payload and type(payload['resume']) is not bool:raise ValueError('resume must be boolean')
    if 'session' in payload and (not isinstance(payload['session'],str) or not payload['session'].strip()):raise ValueError('session must be the actual native session identifier')
    require_project(root)
    _,item=work_item_read(root,identifier)
    if item['status']=='completed':return {'status':'completed','work_item':identifier,'next_action':'report'}
    if item['status']=='failed':return respond(identifier,'report_terminal_failure',constraints=['Retry requires a new related Work Item; failed never reopens.'])
    ref=workspaces.reference(root)
    if workspaces.config(root)['mode']=='isolated' and not ref:
        row=workspaces.registry(root)['items'].get(identifier)
        if row is None:raise ValueError('Registered Workspace is missing; do not create another Work Item')
        target=Path(row[row.get('active_scope','workspace')])
        session=os.environ.get('SPECTHREAD_AGENT_SESSION') or os.environ.get('CODEX_THREAD_ID') or payload.get('session')
        entry=row.get('agent_entry') or {}
        if payload.get('adapter'):workspaces.enter(root,identifier,payload['adapter'])
        elif entry.get('root')!=str(target) or not session or entry.get('session')!=session:
            return respond(identifier,'workspace_entry',['actual native adapter proof'],root=str(target),constraints=['Same Work and Workspace; no silent Direct fallback.'])
        private={key:value for key,value in payload.items() if key not in ('adapter','integration')}
        # Handle a private metadata failure against the actual Workspace, not
        # against the origin where isolation correctly rejects writes.
        result=run(target,identifier,private,confirm=confirm)
        if result.get('next_action')!='integration_review':return {**result,'root':str(target)}
        plan=payload.get('integration')
        if plan is not None:
            mapping(plan,'integration')
            plan={**plan,'completion':result['completion']}
        merged=workspaces.integrate(root,identifier,plan)
        if merged['status']=='integrated':return {'status':'completed','work_item':identifier,'origin':str(root),'next_action':'report'}
        return respond(identifier,'semantic_integration',['review actual latest source/candidate impacts and conflicts'],integration=merged)
    workspaces.guard(root,'develop-run',identifier)
    if item['status']=='suspended' and payload.get('resume') is not True:
        return respond(identifier,'resume_decision',['resume:true only after actual intent to resume'])
    if 'scope' in payload:
        scoped=scope_change(root,identifier,payload['scope'],confirm)
        if scoped:return scoped
    _,item=work_item_read(root,identifier)
    if item.get('discovery_pending') and not item['declared_features']:
        return respond(identifier,'official_work',['Discovery READY and confirmed initial scope'],constraints=['No permanent provisional Feature UUID.'])
    require_project(root,scope=item['declared_features']+item['actual_features'])
    if item.get('kind')!='reconciliation':
        from .analysis import develop_check, recheck_context, record_analysis
        if 'analysis' in payload:
            record_analysis(root,mapping(payload['analysis'],'actual rechecked analysis'))
        try:
            develop_check(root,item['declared_features']+item['actual_features'])
        except ValueError as error:
            # No extra scan on valid runs. Enrich a real stale-analysis failure,
            # preserving structural/critical-dependency errors as blockers.
            try:recheck=recheck_context(root,item['declared_features']+item['actual_features'])
            except (OSError,ValueError,KeyError,TypeError,AttributeError):raise error
            if recheck:
                return semantic_request(root,identifier,'semantic_analysis_recheck',payload,analysis=recheck,
                                        contract=describe('analysis-record'),constraints=['Do not auto-refresh hashes or invent READY; actual semantic reassessment is required.'])
            raise
    if item.get('verification',{}).get('revisions') and set(item['verification']['revisions'][-1]['scope'])!=set(item['declared_features']+item['actual_features']) and 'preparation' not in payload:
        return semantic_request(root,identifier,'semantic_assessment',payload)
    if 'policy' in payload:
        preview=verification.registry_preview(root,mapping(payload['policy'],'verification policy'))
        token=content_hash(preview)
        from .office import active_role
        if preview['approval_required']:
            if confirm is not None and confirm!=token:raise ValueError('Verification policy approval target changed')
            if confirm is None and not active_role(root,'ceo'):
                return respond(identifier,'user_approval',['actual approval of verification policy'],approval={**preview,'approval_hash':token})
        verification.apply_registry(root,preview)
        # Consume only the approval actually used by this phase; idempotent
        # policy replay must not consume a later semantic-preparation approval.
        if preview['approval_required']:confirm=None
    if verification.registry(root,configured=False)['status']!='configured':
        result=semantic_request(root,identifier,'semantic_verification_policy',payload,contract=describe()['input']['policy'])
        result['required_input'].insert(0,'policy');return result
    if 'preparation' in payload:
        plan=mapping(payload['preparation'],'preparation')
        if set(plan)-{'profile','gates'}:raise ValueError('Core owns transitions; submit actual procedures at the top level')
        plan=deepcopy(plan)
        for gate in plan.get('gates',[]):
            mapping(gate,'additional Gate')
            gate.setdefault('targets',list(dict.fromkeys(item['declared_features']+item['actual_features'])))
            gate.setdefault('required',True);gate.setdefault('required_for',['verify','complete'])
            if gate.get('kind')=='command' and 'evidence' not in gate:
                import re
                if not isinstance(gate.get('id'),str) or not re.fullmatch(r'[a-zA-Z0-9_.-]{1,100}',gate['id']) or gate['id'] in ('.','..'):
                    raise ValueError('Safe Gate ID is required for existing automatic execution evidence')
                gate['evidence']=[f"docs/sdd/evidence/{identifier}/{gate['id']}.log"];gate['capture_log']=True
        token=signature(root,identifier,plan)
        if not prepared(root,identifier,token):
            result=development.prepare(root,identifier,plan,automatic=True,confirm=confirm,receipt=token)
            if result['action']=='preview':
                from .office import active_role
                if result['approval_required'] and active_role(root,'ceo'):
                    result=development.prepare(root,identifier,plan,confirm=result['approval_hash'],delegated=True,receipt=token)
                else:return respond(identifier,'user_approval',['actual approval of this exact preview'],approval=result)
        elif confirm is not None:raise ValueError('Preparation already applied; do not replay an approval token')
    _,item=work_item_read(root,identifier)
    if not item.get('verification',{}).get('revisions'):
        return semantic_request(root,identifier,'semantic_assessment',payload,contract=describe()['input']['preparation'])
    policy_result=ensure_policy(root,identifier,confirm if 'preparation' not in payload else None)
    if policy_result:
        if policy_result.get('next_action')=='semantic_assessment':return semantic_request(root,identifier,'semantic_assessment',payload,reason=policy_result.get('reason'))
        return policy_result
    if 'procedures' in payload:record_procedures(root,identifier,payload['procedures'])
    if 'source_changes' in payload:
        from .records import update_source_records
        update_source_records(root,payload['source_changes'])
    if 'completion' in payload:retain_completion(root,identifier,payload['completion'])
    reviews=mapping(payload.get('reviews',{}),'reviews')
    # Core owns order and execution; no lock is held while waiting for an agent or command.
    result=stage(root,identifier,'develop',reviews)
    if result:return result
    _,item=work_item_read(root,identifier)
    if item['status'] in ('pending','suspended'):
        from .work_items import update
        update(root,identifier,'in_progress')
    required=set(item['verification']['revisions'][-1]['required_steps'])
    required.update(g['official_step'] for g in item['gate_revisions'][-1]['gates'] if g.get('required') and g.get('official_step'))
    missing=[name for name in ORDER if name in required and not item['verification'].get('steps',{}).get(name)]
    if missing:return respond(identifier,'official_work',missing,features=item['declared_features'])
    if not item.get('governance',{}).get('completion_requested'):
        return respond(identifier,'implementation_or_semantic_verification',['completion.findings after actual scoped implementation and verification'])
    verification.steps_required(root,item)
    for phase in ('verify','complete'):
        result=stage(root,identifier,phase,reviews)
        if result:return result
    _,item=work_item_read(root,identifier)
    completion={key:deepcopy(item[key]) for key in ('findings','development_context') if key in item}
    completion['actual_features']=item['actual_features']
    if 'completion_evidence' in item.get('governance',{}):completion['evidence']=item['governance']['completion_evidence']
    if ref:return respond(identifier,'integration_review',completion=completion,origin=ref['origin'])
    result=development.finish(root,identifier,completion)
    return {**result,'next_action':'report'}


def run(root, identifier, payload, *, confirm=None):
    try:
        from .records import read_scope
        with read_scope():result=_run(root,identifier,payload,confirm)
    except Exception as error:
        # A failed metadata/semantic submission cannot silently reuse an older
        # completion request on an empty resume. Valid completed phases survive.
        try:
            require_project(root);workspaces.guard(root,'develop-run',identifier)
            with staged_work(root) as state:
                doc,item=work_item(root,identifier,editable=True)
                if item.get('governance',{}).get('completion_requested') is True:
                    item['governance']['completion_requested']=False
                    write_document(root,'work-items.yaml',doc);state['commit']=True
        except Exception:pass
        result={'status':'blocked','work_item':identifier,'next_action':'repair',
                'error':{'code':'governance_blocked' if isinstance(error,(OSError,ValueError,KeyError,TypeError)) else 'core_internal_error','reason':str(error),'type':type(error).__name__,'retryable_after_change':True},
                'constraints':['Use describe/help first; inspect only relevant internals for a genuine unresolved Core defect.']}
    if result.get('status')=='completed':
        try:result['verification']=development.completion_report(root,identifier)
        except Exception as error:
            # Presentation cannot reopen/undo a completed Work or fabricate proof.
            result['verification']={'available':False,'original_output_required':True,
                                    'reason':str(error),'detail':f'query --work {identifier} --history'}
    # Work observations must not create a second alias for a native session.
    observe_core(root,identifier,result['status'],result.get('next_action','report'))
    return result
