"""Explicit read-only projection of registered project records for Sync."""
import re
from uuid import UUID, uuid5

from .baseline import project_path
from .concurrency import project_lock, runtime_path
from .records import read_document
from .workspaces import reference


_ENTRY = re.compile(r"^\s*[-*]\s+\*\*((?:N?FR|SL|D)-[A-Za-z0-9_-]+)\*\*\s*:\s*(.+)$")


def _entries(path, prefixes):
    if not path.is_file():
        return []
    rows = []
    in_code = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            in_code = not in_code
        elif not in_code and (match := _ENTRY.fullmatch(line)) and match[1].startswith(prefixes):
            rows.append({"id": match[1], "text": match[2]})
    from collections import Counter
    counts=Counter(row['id'] for row in rows)
    return [row for row in rows if counts[row['id']]==1]


def _uuid(value):
    try:return isinstance(value,str) and str(UUID(value))==value
    except (ValueError,TypeError,AttributeError):return False


def _text(value,limit=20000):
    return isinstance(value,str) and bool(value.strip()) and len(value)<=limit


def snapshot(root):
    """Publish existing completed facts, not current development validation."""
    if reference(root) is not None:raise ValueError("Team 발행은 Original Project에서 실행하세요")
    with project_lock(root,'publish'),project_lock(root):
        if (runtime_path(root)/'transaction.json').exists():raise ValueError('미완료 원본 반영 트랜잭션을 먼저 복구하세요')
        document=read_document(root,'features.yaml');project_id=document.get('project_id')
        if not _uuid(project_id):raise ValueError('유효한 프로젝트 UUID가 필요합니다. 먼저 Team 연결을 확인하세요')
        features=document.get('features',[]);works=read_document(root,'work-items.yaml').get('work_items',[])
        if not isinstance(features,list) or not isinstance(works,list):raise ValueError('Feature/Work Item 목록 형식을 확인하세요')
        open_rows=[row for row in works if isinstance(row,dict) and row.get('status') not in ('completed','failed')]
        scope_unknown=any(not isinstance(row.get(field,[]),list) or any(not _uuid(id) for id in row.get(field,[])) for row in open_rows for field in ('declared_features','actual_features'))
        active_scope={id for row in open_rows for field in ('declared_features','actual_features') if isinstance(row.get(field),list) for id in row[field] if isinstance(id,str)}
        # Ambiguous duplicate identities cannot be published reliably.
        from collections import Counter
        duplicates={key for key,count in Counter(row.get('id') for row in features if isinstance(row,dict) and isinstance(row.get('id'),str)).items() if count>1}
        records=[{'kind':'project','id':project_id,'content':{'project_id':project_id}}]
        skipped=0;only_new=[];valid_features=set();special=[]
        for row in features:
            if not isinstance(row,dict) or not _uuid(row.get('id')) or row.get('id') in duplicates or not _text(row.get('name'),1000) or row.get('status') not in ('active','retired'):
                skipped+=1;continue
            dependencies=row.get('dependencies',[])
            if not isinstance(dependencies,list) or any(not isinstance(d,dict) or not _uuid(d.get('feature_id')) or not _text(d.get('type'),40) for d in dependencies):
                skipped+=1;continue
            content={key:row[key] for key in ('id','name','status')}
            content['dependencies']=[{key:d[key] for key in ('feature_id','type')} for d in dependencies]
            if scope_unknown or row['id'] in active_scope:
                only_new.append({'kind':'feature','id':row['id']})
            elif row['status']=='active' and isinstance(row.get('spec_path'),str):
                try:
                    path=project_path(root,row['spec_path']+'/spec.md')
                    entries=_entries(path,('FR-','NFR-'))
                    if entries:content['requirements']=[e for e in entries if _text(e['id'],200) and _text(e['text'])]
                    for logic in _entries(path,('SL-',)):
                        if not _text(logic['id'],200) or not _text(logic['text']):continue
                        identifier=str(uuid5(UUID(row['id']),'special_logic:'+logic['id']))
                        special.append({'kind':'special_logic','id':identifier,'content':{'id':identifier,'feature_id':row['id'],'key':logic['id'],'text':logic['text']}})
                except (OSError,ValueError):skipped+=1;only_new.append({'kind':'feature','id':row['id']})
            valid_features.add(row['id']);records.append({'kind':'feature','id':row['id'],'content':content})
        # Omit incomplete dependency mappings, rather than inventing relationships.
        while True:
            invalid={r['id'] for r in records if r['kind']=='feature' and any(d['feature_id'] not in valid_features for d in r['content']['dependencies'])}
            if not invalid:break
            valid_features-=invalid;records=[r for r in records if r['id'] not in invalid];skipped+=len(invalid)
        special=[r for r in special if r['content']['feature_id'] in valid_features]
        if not open_rows:
            records.extend(special)
            try:
                for decision in _entries(project_path(root,'.specify/baseline/decisions.md'),('D-',)):
                    if not _text(decision['id'],200) or not _text(decision['text']):continue
                    identifier=str(uuid5(UUID(project_id),'decision:'+decision['id']))
                    records.append({'kind':'decision','id':identifier,'content':{'id':identifier,'key':decision['id'],'text':decision['text']}})
            except (OSError,ValueError):skipped+=1
        duplicates={key for key,count in Counter(row.get('id') for row in works if isinstance(row,dict) and isinstance(row.get('id'),str)).items() if count>1}
        for row in works:
            if not isinstance(row,dict) or row.get('status')!='completed':continue
            result=row.get('validation')
            scopes=[row.get('declared_features'),row.get('actual_features')]
            if not _uuid(row.get('id')) or row.get('id') in duplicates or not isinstance(result,dict) or result.get('status')!='passed' or any(not isinstance(ids,list) or any(not isinstance(id,str) or id not in valid_features for id in ids) for ids in scopes):
                skipped+=1;continue
            gates=result.get('gate_status')
            if not isinstance(gates,list) or not gates or any(not isinstance(g,dict) or not _text(g.get('id'),200) or g.get('status')!='PASS' for g in gates):
                skipped+=1;continue
            content={key:row[key] for key in ('id','status','declared_features','actual_features')}
            content['validation']={'status':'passed','gates':[{'id':g['id'],'status':g['status']} for g in gates]}
            developer=row.get('developer')
            if isinstance(developer,dict) and _uuid(developer.get('id')) and _text(developer.get('name'),1000):content['developer']={k:developer[k] for k in ('id','name')}
            for field,allowed in [('request_context',{'background','objective','requirements','constraints'}),('development_context',{'background','objective','requirements','constraints','direction','decisions','changes','special_logic_changes','outcome','unresolved'})]:
                context=row.get(field)
                if isinstance(context,dict):
                    selected={k:v for k,v in context.items() if k in allowed and _text(v)}
                    if selected:content[field]=selected
            from datetime import datetime
            for field in ('started_at','completed_at'):
                try:
                    value=row.get(field)
                    if _text(value,40) and datetime.fromisoformat(value).utcoffset() is not None:content[field]=value
                except ValueError:pass
            records.append({'kind':'work_item','id':row['id'],'content':content})
        return {'project_id':project_id,'records':records,'partial':bool(open_rows or skipped),'only_if_new':only_new,'excluded_count':skipped}
