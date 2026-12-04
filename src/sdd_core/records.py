"""Atomic writes for the existing Baseline files."""
from copy import deepcopy
from .concurrency import metadata_transaction
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import yaml

from .baseline import BaselineLoader, mapping, project_path

SCHEMA_VERSION = 1


class Document(dict):
    def __init__(self, value):
        super().__init__(value)
        self.original = deepcopy(value)


def merge_changes(before, ours, current, path=''):
    """CAS only changed records. Divergent edits to one record are conflicts."""
    if ours == before:
        return deepcopy(current)
    if current == before or ours == current:
        return deepcopy(ours)
    if isinstance(before, dict) and isinstance(ours, dict) and isinstance(current, dict):
        result = deepcopy(current)
        for key in set(before) | set(ours):
            if key in before and key in ours and before[key] == ours[key]:
                continue
            if key not in ours:
                if key in current and current[key] != before[key]:
                    raise ValueError(f'동시 변경 충돌: {path}/{key}')
                result.pop(key, None)
            elif key not in before:
                if key in current and current[key] != ours[key]:
                    if isinstance(ours[key],dict) and isinstance(current[key],dict):
                        result[key]=merge_changes({},ours[key],current[key],path+'/'+key);continue
                    if key in ('gates','sources','dependencies','features','mappings') and isinstance(ours[key],list) and isinstance(current[key],list):
                        result[key]=merge_changes([],ours[key],current[key],path+'/'+key);continue
                    raise ValueError(f'동시 추가 충돌: {path}/{key}')
                result[key] = deepcopy(ours[key])
            else:
                if key not in current:
                    raise ValueError(f'동시 삭제 충돌: {path}/{key}')
                result[key] = merge_changes(before[key], ours[key], current[key], path+'/'+key)
        return result
    # Baseline identity lists: records are indivisible; same-ID races are rejected.
    identities = {'work_items':'id', 'features':'id', 'mappings':'feature_id','gates':'id','sources':'path','dependencies':('feature_id','type')}
    field = identities.get(path.rsplit('/',1)[-1])
    if field and all(isinstance(v,list) for v in (before,ours,current)):
        maps=[]
        for rows in (before,ours,current):
            fields=field if isinstance(field,tuple) else (field,)
            if any(not isinstance(row,dict) or any(key not in row for key in fields) for row in rows):break
            def identity(row):return tuple(row[key] for key in fields)
            values={identity(row):row for row in rows}
            if len(values)!=len(rows):raise ValueError('중복 레코드 ID')
            maps.append(values)
        if len(maps)==3:
            base,own,latest=maps
            result=deepcopy(latest)
            for key in set(base)|set(own):
                if base.get(key)==own.get(key):continue
                if latest.get(key)!=base.get(key) and latest.get(key)!=own.get(key):
                    if path.rsplit('/',1)[-1]=='work_items' or key not in latest or key not in own:
                        raise ValueError(f'동일 레코드 동시 변경 충돌: {path}/{key}')
                    result[key]=merge_changes(base.get(key,{}),own[key],latest[key],path+'/'+str(key));continue
                if key in own:result[key]=deepcopy(own[key])
                else:result.pop(key,None)
            order=[identity(row) for row in current]+[identity(row) for row in ours if identity(row) not in latest]
            return [result[key] for key in order if key in result]
    raise ValueError(f'동시 변경 충돌: {path}')



from contextlib import contextmanager
from contextvars import ContextVar
_staged = ContextVar('sdd_work_item_transaction', default=None)
_read_cache = ContextVar('sdd_governance_request_reads', default=None)


@contextmanager
def read_scope():
    # Parse unchanged bytes once per Core invocation. No persisted/frozen cache.
    token=_read_cache.set({})
    try:yield
    finally:_read_cache.reset(token)



@contextmanager
def staged_work(root):
    """One short metadata-locked transaction; no disk writes until full validation."""
    from .concurrency import project_lock
    with project_lock(root):
        before = read_document(root, 'work-items.yaml')
        state = {'root': root.resolve(), 'document': dict(before), 'commit': False}
        token = _staged.set(state)
        try:
            yield state
        except BaseException:
            raise
        else:
            _staged.reset(token)
            token = None
            if state['commit']:
                after = Document(before);after.clear();after.update(state['document'])
                write_document(root, 'work-items.yaml', after)
        finally:
            if token is not None:_staged.reset(token)


def _read_value(root, name):
    """Private borrowed value for read-only consumers; every call rereads bytes."""
    state = _staged.get()
    if state is not None and state['root']==root.resolve() and name=='work-items.yaml':
        return state['document']
    path = project_path(root, f".specify/baseline/{name}")
    contents=path.read_bytes()
    cache=_read_cache.get()
    if cache is None:return mapping(yaml.load(contents.decode('utf-8'),Loader=BaselineLoader),name)
    key=(str(root.resolve()),name)
    cached=cache.get(key)
    if cached is None or cached[0]!=contents:
        cached=(contents,mapping(yaml.load(contents.decode('utf-8'),Loader=BaselineLoader),name));cache[key]=cached
    return cached[1]


def read_document(root, name):
    state = _staged.get()
    if state is not None and state['root']==root.resolve() and name=='work-items.yaml':
        return Document(deepcopy(state['document']))
    value=_read_value(root,name)
    return Document(value if _read_cache.get() is None else deepcopy(value))


@metadata_transaction
def write_document(root, name, data):
    state = _staged.get()
    if state is not None and state['root']==root.resolve():
        if name!='work-items.yaml':raise ValueError('개발 준비는 Work Item 외 기록을 변경할 수 없습니다')
        state['document']=merge_changes(data.original,dict(data),state['document']) if isinstance(data,Document) else deepcopy(dict(data))
        return
    path = project_path(root, f".specify/baseline/{name}")
    if path != root.resolve() / ".specify/baseline" / name:
        raise ValueError("Baseline 관리 파일은 심볼릭 링크를 사용할 수 없습니다")
    current=mapping(yaml.load(path.read_text(encoding='utf-8'),Loader=BaselineLoader),name) if path.exists() else None
    if isinstance(data, Document) and current is not None:
        data = merge_changes(data.original, dict(data), current)
    if current==dict(data):return
    text = yaml.dump(dict(data),Dumper=getattr(yaml,'CSafeDumper',yaml.SafeDumper),allow_unicode=True,sort_keys=False)
    if path.is_file() and path.read_text(encoding="utf-8") == text:
        return
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(text)
            stream.close()
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


@metadata_transaction
def write_markdown(root, name, expected_hash, text):
    import hashlib
    if name not in ('project.md','architecture.md','decisions.md') or not isinstance(text,str):
        raise ValueError('공통 Markdown Baseline만 수정할 수 있습니다')
    path=project_path(root,'.specify/baseline/'+name)
    if path.is_symlink():raise ValueError('관리 Markdown 심볼릭 링크 거부')
    current=path.read_bytes()
    if hashlib.sha256(current).hexdigest()!=expected_hash:
        raise ValueError('공통 Markdown이 변경됐습니다. 현재 내용과 다시 대조하세요')
    if current!=text.encode('utf-8'):
        from .version_sync import write_file
        write_file(root,'.specify/baseline/'+name,text.encode('utf-8'))


@metadata_transaction
def update_sources(root, base, updated):
    from .baseline import read_records, require_reference, source_paths
    doc=Document(base);doc.clear();doc.update(updated)
    current=read_document(root,'source-map.yaml')
    merged=merge_changes(base,updated,current)
    features=read_records(root,'features.yaml','features')
    ids={row['id'] for row in features};active={row['id'] for row in features if row['status']=='active'}
    seen=set()
    for row in merged['mappings']:
        id=row['feature_id'];require_reference(id,ids,'mapping.feature_id')
        if id in seen:raise ValueError('중복 Source Map Feature')
        seen.add(id)
        previous=next((value for value in current['mappings'] if value['feature_id']==id),None)
        names=source_paths(row['sources'])
        if previous==row:continue
        if len(row['sources'])!=len(names):raise ValueError('중복 Source Map 경로')
        for name in names:
            if id in active and not project_path(root,name).is_file():raise ValueError('Source Map 파일 없음')
    write_document(root,'source-map.yaml',doc)


@metadata_transaction
def update_source_records(root, changes):
    """Patch explicitly named mapping records without echoing the whole Source Map."""
    from .evidence import content_hash
    if not isinstance(changes,list) or not changes:raise ValueError('Source Map 변경 배열이 필요합니다')
    base=read_document(root,'source-map.yaml');updated=deepcopy(dict(base));seen=set()
    registered={row['id'] for row in read_document(root,'features.yaml')['features']}
    for change in changes:
        if not isinstance(change,dict) or set(change)!={'feature_id','expected','sources'}:raise ValueError('feature_id/expected/sources가 필요합니다')
        identifier=change['feature_id']
        if not isinstance(identifier,str) or identifier in seen:raise ValueError('중복/잘못된 Feature 변경')
        if identifier not in registered:raise ValueError('등록 Feature가 아닙니다')
        seen.add(identifier)
        old=next((row for row in updated['mappings'] if row['feature_id']==identifier),None)
        if change['expected']!=(content_hash(old) if old is not None else None):raise ValueError('Source Map 레코드가 변경됐습니다')
        replacement = None
        if change['sources'] is not None:
            if not isinstance(change['sources'],list):raise ValueError('sources는 배열 또는 명시적 삭제 null입니다')
            previous = {source['path']: source for source in old['sources']} if old else {}
            sources = []
            for source in change['sources']:
                from .baseline import mapping, nonempty
                source = mapping(source, 'source'); path = nonempty(source.get('path'), 'source.path')
                merged = {**previous.get(path, {}), **source}
                found=next((entry for entry in sources if entry['path']==path),None)
                if found is not None and found!=merged:raise ValueError('같은 Source Map 경로의 부가정보 충돌')
                if found is None: sources.append(merged)
            positions = {source['path']: index for index, source in enumerate(old['sources'])} if old else {}
            sources.sort(key=lambda source:positions.get(source['path'],len(positions)))
            replacement = {**(old or {}), 'feature_id': identifier, 'sources': sources}
        if old == replacement: continue
        position = updated['mappings'].index(old) if old is not None else len(updated['mappings'])
        updated['mappings']=[row for row in updated['mappings'] if row['feature_id']!=identifier]
        if replacement is not None: updated['mappings'].insert(position, replacement)
    update_sources(root,dict(base),updated)
