"""Bounded development entry/preparation/verification, using existing Core rules."""
from copy import deepcopy
from pathlib import Path

from .baseline import mapping, nonempty, project_path, read_records, validate
from .concurrency import metadata_transaction
from .evidence import content_hash, planned_inputs
from .records import read_document, staged_work


def git_context(root):
    """One bounded read-only fact, never Git initialization or configuration."""
    import os,subprocess
    try:
        result=subprocess.run(['git','rev-parse','--is-inside-work-tree'],cwd=root,capture_output=True,
                              text=True,encoding='utf-8',errors='replace',timeout=3,
                              env={**os.environ,'GIT_OPTIONAL_LOCKS':'0'})
        return {'available':result.returncode==0 and result.stdout.strip()=='true'}
    except (OSError,subprocess.TimeoutExpired):return {'available':None}


def completion_evidence(root, rows):
    """Existing explicit completion reference contract; no new verification rule."""
    if not isinstance(rows,list) or not rows or any(not isinstance(row,dict) or not isinstance(row.get('ref'),str) or not row['ref'].strip() for row in rows):
        raise ValueError('completion.evidence는 비어 있지 않은 [{"ref":"프로젝트 상대 증거 경로"}] 배열입니다. 기본은 evidence를 생략해 Core의 실제 Gate 증거를 사용하세요.')
    for row in rows:project_path(root,row['ref'].partition('#')[0])


def entry_contract(root):
    """Select existing public schemas; never a second policy/approval engine."""
    from .governance import describe
    full=describe();inputs={'preparation':{'profile':deepcopy(full['input']['preparation']['profile'])}}
    required=['preparation.profile']
    if read_document(root,'verification.yaml')['status']!='configured':
        inputs['policy']=deepcopy(full['input']['policy']);required.append('policy')
    return {'required_input':required,'input_contract':inputs,
            'contract_notes':{'basis_contract':full['basis_contract'],'risk_rule':full['risk_rule'],'constraints':full['constraints'],
                              'optional_fields':['preparation.gates','reviews','completion','source_changes','analysis','scope','adapter','integration'],
                              'full_contract':'describe develop-run'}}


def completion_report(root, identifier):
    """Stored final proof, not a current-input revalidation or another test run."""
    from .gates import work_item,result_summary
    _,item=work_item(root,identifier)
    if item['status']!='completed':raise ValueError('완료 전 검증 요약을 만들 수 없습니다')
    statuses=item.get('validation',{}).get('gate_status',[])
    gates=[];incomplete=not bool(statuses)
    for status in statuses:
        history=item.get('gate_results',{}).get(status['id'],[])
        if not history:
            incomplete=True;gates.append({**status,'detail_required':True});continue
        stored=history[-1];summary=result_summary(stored)
        execution=stored.get('execution',{})
        # Unknown stdout may contain arbitrary-language warnings. Never infer
        # absence of warnings from a regex or from exit 0 alone.
        detail_required=bool(execution.get('stdout')) or stored.get('status')!='PASS'
        gates.append({'id':status['id'],**summary,
                      'execution_records':sum(bool(r.get('execution')) and not r.get('reused_from') for r in history),
                      'original_output_required':detail_required})
        incomplete=incomplete or detail_required
    available=bool(statuses) and all(row.get('status')=='PASS' for row in statuses) and all(gate.get('status')=='PASS' and not gate.get('detail_required') for gate in gates)
    incomplete=incomplete or not available
    return {'available':available,'basis':'recorded_completion','completed_at':item.get('completed_at'),
            'current_inputs_rechecked':False,'gates':gates,'original_output_required':incomplete,
            'detail':f'query --work {identifier} --history',
            'note':'Stored proof at completion; not a fresh PASS after later changes. stderr is returned verbatim. Omitted stdout requires original review; no generic warning-free or test-case-count inference.'}


def session(root, agent=None):
    from .version_sync import require_project, __version__
    from .workspaces import config, reference
    from .work_items import developer_profile
    require_project(root, agent)
    index=read_document(root,'features.yaml')
    paths=['.specify/baseline/'+name for name in ('project.md','architecture.md')]
    constitution='.specify/memory/constitution.md'
    if project_path(root,constitution).is_file():paths.append(constitution)
    # Return bounded source excerpts, not a new authoritative summary or history.
    sources={name:{'text':project_path(root,name).read_text(encoding='utf-8')[:4000],
                   'truncated':project_path(root,name).stat().st_size>4000} for name in paths}
    policy=read_document(root,'verification.yaml')
    return {'status':'PASS','core':__version__,'mode':config(root)['mode'],'workspace':reference(root),'git':git_context(root),
            'developer':developer_profile(root),'sources':sources,'fingerprints':planned_inputs(root,paths),
            'features':[{'id':row['id'],'name':row['name'],'status':row['status'],'spec_path':row['spec_path']} for row in index['features']],
            'verification':{'status':policy['status'],'path':'.specify/baseline/verification.yaml'},
            'next':'Identify target; query only its current artifacts. Reuse valid session facts; no history by default.'}


def query(root, *, feature=None, work=None, history=False, document=None, section=None):
    if document is not None:
        # Existing official/Baseline Markdown only; never arbitrary external paths.
        name=nonempty(document,'문서 경로')
        if not name.endswith('.md') or not name.startswith(('specs/','.specify/baseline/','.specify/memory/','docs/sdd/')):
            raise ValueError('공식 또는 SDD Markdown 경로를 지정하세요')
        path=project_path(root,name);text=path.read_text(encoding='utf-8')
        if section:
            lines=text.splitlines();start=None;depth=None;selected=[];fence=None
            for line in lines:
                stripped=line.lstrip()
                if stripped.startswith(('```','~~~')):
                    mark=stripped[:3]
                    if fence is None:fence=mark
                    elif fence==mark:fence=None
                    if start is not None:selected.append(line)
                    continue
                heading=line.lstrip('#').strip() if fence is None and line.startswith('#') else None
                if start is None:
                    if heading==section:start=True;depth=len(line)-len(line.lstrip('#'));selected.append(line)
                elif heading is not None and len(line)-len(line.lstrip('#'))<=depth:break
                else:selected.append(line)
            if start is None:raise ValueError('해당 문서 절이 없습니다')
            text='\n'.join(selected)
        return {'path':name,'text':text,'fingerprint':planned_inputs(root,[name])}
    if work:
        from .gates import work_item_read
        _,item=work_item_read(root,work)
        if history: return {'work_item':item}
        from .gates import latest_revision
        from .evidence import current_result
        fields = ('id','status','kind','declared_features','actual_features','related_work_item',
                  'request_context','development_context','findings','developer','started_at','completed_at')
        current = {key:deepcopy(item[key]) for key in fields if key in item}
        revision = None
        if item.get('gate_revisions'):
            try: revision = latest_revision(root,item)
            except ValueError as error:
                # A read must remain usable for repair/restore without asserting PASS.
                current['gate_state'] = {'status':'BLOCKED','reason':str(error)}
        current['gates'] = [{'id':gate['id'],'required':gate['required'],
                             'status':current_result(root,(item.get('gate_results',{}).get(gate['id']) or [None])[-1],{**gate,'revision':revision['hash']})}
                            for gate in revision['gates']] if revision else []
        verification=item.get('verification',{})
        current['verification'] = deepcopy(verification.get('revisions', [])[-1]) if verification.get('revisions') else {}
        current['procedures'] = {key:deepcopy(rows[-1]) for key,rows in verification.get('steps',{}).items() if rows}
        return {'work_item':current,'detail':'Use query --work ID --history only for required historical evidence.'}
    if not feature:raise ValueError('Feature, Work Item 또는 문서의 명시적 식별자가 필요합니다')
    index=read_document(root,'features.yaml')
    row=next((row for row in index['features'] if row['id']==feature),None)
    if row is None:raise ValueError('등록 Feature가 없습니다')
    result={'feature':row,'source_map':[r for r in read_document(root,'source-map.yaml')['mappings'] if r['feature_id']==feature and (row['status']=='active' or history)],
            'verification':{'project':read_document(root,'verification.yaml')['project'],
                            'feature':read_document(root,'verification.yaml')['features'].get(feature)},
            'artifacts':{name:f"{row['spec_path']}/{name}" for name in ('spec.md','plan.md','tasks.md') if project_path(root,f"{row['spec_path']}/{name}").is_file()}}
    result['source_map_versions']={row['feature_id']:content_hash(row) for row in result['source_map']}
    if history:
        result['history']=[item for item in read_records(root,'work-items.yaml','work_items')
                           if feature in item['declared_features']+item['actual_features']]
    return result


def enter(root, agent, features, context=None, *, related=None, discovery=False, assignee=None):
    from .analysis import develop_check
    from .cli import uuid7
    from .version_sync import require_project
    from .work_items import developer_profile, set_developer_profile, update
    from . import workspaces
    require_project(root,agent,features)
    if workspaces.reference(root) is not None:raise ValueError('기존 Workspace에서 새 Work를 중첩 생성하지 않습니다. 원본과 명시적 Work ID를 사용하세요')
    workspaces.guard(root,'start')
    current_developer=developer_profile(root)
    if assignee is not None:
        name=nonempty(assignee,'실제 담당자 이름')
        if current_developer is not None and current_developer['name']!=name:raise ValueError('기존 담당자 변경은 developer-profile로 명시하세요')
        if current_developer is None:set_developer_profile(root,str(uuid7()),name)
    if developer_profile(root) is None:
        return {'status':'BLOCKED','next_action':'assignee_input','required_input':['actual assignee name via --assignee'], 'next':'Ask the actual assignee name; never infer it.'}
    identifier=str(uuid7())
    if discovery:
        if features:raise ValueError('잠정 Discovery에는 확정 Feature를 지정하지 않습니다')
        workspaces.start_discovery(root,identifier,request_context=context)
    else:
        develop_check(root,features)
        update(root,identifier,'pending',features,related=related,request_context=context)
    result={'status':'pending','work_item':identifier,'mode':workspaces.config(root)['mode'],'next_action':'semantic_assessment','required_input':['preparation.profile']}
    if result['mode']=='isolated':
        row=workspaces.create(root,identifier)
        result.update(root=row['workspace'],next_action='workspace_entry',required_input=['actual native adapter proof'])
    else:
        result.update(entry_contract(root))
        result['features']=[]
        for id in features:
            selected=query(root,feature=id)
            result['features'].append({'id':id,'name':selected['feature']['name'],
                'artifacts':selected['artifacts'],'source_map':selected['source_map'],'source_map_versions':selected['source_map_versions']})
    return result


@metadata_transaction
def prepare(root, identifier, plan, *, apply=False, confirm=None, delegated=False, automatic=False, receipt=None):
    from . import verification
    from .gates import prepare_gate_plan,register_gates,require_gates,work_item
    from .work_items import update
    from .version_sync import require_project
    from .workspaces import guard
    _,original=work_item(root,identifier,editable=True)
    require_project(root,scope=original['declared_features']+original['actual_features'])
    guard(root,'profile',identifier)
    mapping(plan,'개발 준비')
    if set(plan)-{'profile','gates','procedures','transition'}:raise ValueError('알 수 없는 개발 준비 입력입니다')
    if type(plan.get('transition',True)) is not bool:raise ValueError('transition은 boolean입니다')
    profile=mapping(plan.get('profile'),'profile')
    extra=plan.get('gates',[])
    if not isinstance(extra,list):raise ValueError('gates는 배열입니다')
    procedures=mapping(plan.get('procedures',{}),'procedures')
    with staged_work(root) as state:
        preview=verification.profile_preview(root,identifier,profile)
        verification.apply_profile(root,identifier,preview,delegated=delegated)
        # Reuse exact classification rationale/basis without asking the Agent to repeat it.
        gate_preview=prepare_gate_plan(root,identifier,{'gates':extra,'reason':profile['reason'],'basis':list(preview['basis'])},compose_policy=True)
        register_gates(root,identifier,gate_preview)
        for name,record in procedures.items():verification.record_step(root,identifier,name,mapping(record,'procedure'))
        _,item=work_item(root,identifier)
        status='pending'
        blockers=[]
        if plan.get('transition',True) and item['status'] in ('pending','suspended'):
            try:require_gates(root,item,'develop')
            except ValueError as error:blockers.append(str(error))
            if not blockers:update(root,identifier,'in_progress');status='in_progress'
        else:status=item['status']
        approval_required=preview['approval_required'] or gate_preview['approval_required']
        # The exact input and actual dependencies bind approval; no generated timestamps.
        basis_paths={ref.partition('#')[0] for ref in set(preview['basis'])|set(gate_preview['basis'])}|set(gate_preview['inputs'])
        for record in procedures.values():basis_paths.update(ref.partition('#')[0] for ref in record.get('evidence',[]));basis_paths.update(record.get('paths',[]))
        approval={'work_item':identifier,'record':content_hash(original),'plan':plan,
                  'inputs':planned_inputs(root,sorted(basis_paths)),
                  'basis':{**preview['basis'],**gate_preview['basis']},
                  'policy':content_hash(read_document(root,'verification.yaml')),
                  'features':content_hash(read_document(root,'features.yaml'))}
        hash=content_hash(approval)
        if automatic and not approval_required and confirm is None:apply=True
        if confirm is not None and confirm!=hash:raise ValueError('승인한 개발 준비 입력이 변경됐습니다')
        if apply and (confirm is not None or approval_required):raise ValueError('구체적 승인 경계는 --apply로 우회할 수 없습니다')
        result={'status':status,'work_item':identifier,'profile':preview['profile'],
                'required_steps':preview['required_steps'],'gates':[{'id':gate['id'],'required_for':gate['required_for']} for gate in gate_preview['gates']],
                'approval_required':approval_required,'approval_hash':hash,'blockers':blockers,
                'next':'Resolve develop Gates' if blockers else 'Implement scoped tasks; record real procedures, then develop-finish'}
        if approval_required:
            result.update(scope=preview['scope'],risks=preview['risks'],reason=profile['reason'],
                          gate_definitions=gate_preview['gates'],approval_reasons=preview['approval_reasons'])
        if delegated:
            from .office import active_role
            if confirm is None or not active_role(root,'ceo'):raise ValueError('현재 유효한 CEO 위임과 정확한 확인 해시가 필요합니다')
        if apply or confirm is not None:
            if receipt:
                doc=read_document(root,'work-items.yaml');row=next(row for row in doc['work_items'] if row['id']==identifier)
                row.setdefault('governance',{})['preparation']={'signature':receipt,'profile':row['verification']['revisions'][-1]['hash'],'gates':row['gate_revisions'][-1]['hash']}
                from .records import write_document
                write_document(root,'work-items.yaml',doc)
            state['commit']=True;result['action']='applied';result.pop('approval_hash',None)
        else:result['action']='preview'
    return result


def finish(root, identifier, plan):
    from .cli import complete_work
    from .gates import work_item,gate_status,execute_gate
    from .verification import record_step
    from .version_sync import require_project
    from .workspaces import guard,reference
    from .work_items import check_findings
    if reference(root):raise ValueError('Isolated는 원본 workspace integrate의 완료 경계를 사용하세요')
    guard(root,'complete',identifier)
    _,item=work_item(root,identifier,editable=True)
    require_project(root,scope=item['declared_features']+item['actual_features'])
    mapping(plan,'완료 계획')
    if set(plan)-{'actual_features','findings','evidence','development_context','procedures'}:raise ValueError('알 수 없는 완료 입력입니다')
    check_findings(plan.get('findings'))
    if not plan.get('findings'):raise ValueError('완료 영향 근거가 필요합니다')
    actual=plan.get('actual_features',item['declared_features'])
    if not isinstance(actual,list) or set(actual)-set(item['declared_features']):raise ValueError('실제 Feature 범위를 확인하세요')
    from .baseline import validate_work_item
    proposed=deepcopy(item)
    if 'development_context' in plan:proposed['development_context']=plan['development_context']
    proposed['actual_features']=actual
    validate_work_item(root,proposed,{row['id'] for row in read_records(root,'features.yaml','features')},
                       {row['id'] for row in read_records(root,'work-items.yaml','work_items')})
    if 'evidence' in plan:
        completion_evidence(root,plan['evidence'])
    procedures=plan.get('procedures',{})
    with staged_work(root) as state:
        for name,record in mapping(procedures,'procedures').items():record_step(root,identifier,name,record)
        _,staged=work_item(root,identifier)
        from .verification import steps_required
        steps_required(root,staged)
        state['commit']=True
    # No metadata lock during project commands. The Gate engine rechecks same-item CAS.
    statuses=gate_status(root,work_item(root,identifier)[1],'complete')
    results=[]
    for status in statuses:
        if status['status']=='PASS':results.append({**status,'action':'reuse'});continue
        definition=next(g for g in work_item(root,identifier)[1]['gate_revisions'][-1]['gates'] if g['id']==status['id'])
        if definition['kind']=='review':
            return {'status':'BLOCKED','work_item':identifier,'gate':status['id'],'next':'Submit actual review with gate-run --stdin'}
        result=execute_gate(root,identifier,status['id']);results.append({'id':status['id'],'status':result['status'],'action':'execute'})
        if result['status']!='PASS':return {'status':'BLOCKED','work_item':identifier,'results':results,'next':'Repair affected inputs and retry; preserve unaffected PASS'}
    _,item=work_item(root,identifier)
    # Core already owns current Gate evidence; no echoing all refs back from Agent.
    evidence=list(dict.fromkeys(ref for status in statuses for ref in item['gate_results'][status['id']][-1]['evidence']))
    complete={key:value for key,value in plan.items() if key not in ('procedures',)}
    complete.setdefault('actual_features',actual);complete.setdefault('evidence',[{'ref':ref} for ref in evidence])
    complete_work(root,identifier,complete)
    return {'status':'completed','work_item':identifier,'results':results,'next':'Report outcome; Git and Team publication remain explicit user actions'}
