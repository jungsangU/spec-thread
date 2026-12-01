"""Read numeric provider usage from its own session transcript; never copy messages."""
import json
import os
from pathlib import Path

LIMIT=2*1024*1024


def claude_usage(raw, roots):
    if raw.get('hook_event_name') not in ('Stop','PreToolUse','PostToolUse','UserPromptSubmit','SessionEnd'):return None
    name=raw.get('transcript_path');session=raw.get('session_id')
    if not isinstance(name,str) or not isinstance(session,str):return None
    config=Path(os.environ.get('CLAUDE_CONFIG_DIR',Path.home()/'.claude')).expanduser().resolve()
    try:
        path=Path(name).resolve(strict=True)
        if path.name!=session+'.jsonl' or not path.is_relative_to(config/'projects') or not path.is_file():return None
        with path.open('rb') as stream:
            head=stream.read(256*1024);size=path.stat().st_size
            stream.seek(max(0,size-LIMIT));tail=stream.read(LIMIT)
        def rows(content):
            for line in content.splitlines():
                try:
                    value=json.loads(line)
                    if isinstance(value,dict):yield value
                except (ValueError,RecursionError):pass
        allowed={root.resolve() for root in roots}
        if not any(isinstance(row.get('cwd'),str) and Path(row['cwd']).resolve() in allowed and row.get('sessionId',row.get('session_id'))==session for row in rows(head)):
            return None
        messages={}
        for row in rows(tail):
            if row.get('type')!='assistant' or row.get('sessionId',row.get('session_id'))!=session:continue
            message=row.get('message')
            if not isinstance(message,dict) or not isinstance(message.get('id'),str):continue
            usage=message.get('usage')
            if not isinstance(usage,dict):continue
            keys=('input_tokens','output_tokens','cache_read_input_tokens','cache_creation_input_tokens')
            selected={k:v for k,v in usage.items() if k in keys and type(v) is int and 0<=v<=10**12}
            if 'input_tokens' in selected and 'output_tokens' in selected:messages[message['id']]=selected
        if not messages:return None
        return {'usage':{k:sum(u[k] for u in messages.values()) for k in keys if all(k in u for u in messages.values())},'usage_cumulative':True,'usage_partial':size>LIMIT}
    except (OSError,ValueError,TypeError,RuntimeError):return None


def codex_usage(session, roots, *, transcript_path=None):
    """Read the latest provided counter for one verified native Codex session.

    Hook session IDs can refer to payload.session_id rather than the rollout's
    thread ID (payload.id). Discovery reads bounded metadata in dated folders;
    only a matching project's matching session is opened for usage rows.
    """
    from datetime import datetime, timedelta, timezone
    from uuid import UUID
    from .events import token_usage
    try:
        identifier=UUID(session)
        if str(identifier)!=session:return None
        home=Path(os.environ.get('CODEX_HOME',Path.home()/'.codex')).expanduser().resolve()
        base=home/'sessions'
        allowed={Path(root).resolve() for root in roots}
        paths=[]
        if transcript_path:
            paths=[Path(transcript_path)]
        elif identifier.version==7:
            created=datetime.fromtimestamp((identifier.int>>80)/1000,timezone.utc).date()
            now=datetime.now(timezone.utc).date()
            dates=sorted({date+timedelta(days=offset) for date in (created,now) for offset in (-1,0,1)},reverse=True)
            # Exact filename lookup first; a bounded metadata lookup also handles
            # the distinct runtime session_id used by current native Hooks.
            for date in dates:
                folder=base/date.strftime('%Y/%m/%d')
                paths.extend(list(folder.glob('rollout-*-'+session+'.jsonl'))[:2])
            for date in dates:
                folder=base/date.strftime('%Y/%m/%d')
                paths.extend(sorted(folder.glob('rollout-*.jsonl'),key=lambda p:p.stat().st_mtime,reverse=True)[:8])
        for candidate in dict.fromkeys(paths):
            try:
                path=candidate.resolve(strict=True)
                if not path.is_relative_to(base) or not path.is_file():continue
                with path.open('rb') as stream:
                    head=stream.readline(256*1024)
                    if not head.endswith(b'\n'):continue
                    record=json.loads(head)
                    meta=record.get('payload',{})
                    if record.get('type')!='session_meta' or not isinstance(meta,dict):continue
                    if session not in (meta.get('id'),meta.get('session_id')):continue
                    thread=meta.get('id')
                    if not isinstance(thread,str) or not path.name.endswith('-'+thread+'.jsonl'):continue
                    if not isinstance(meta.get('cwd'),str) or Path(meta['cwd']).resolve() not in allowed:continue
                    size=path.stat().st_size
                    stream.seek(max(0,size-LIMIT));tail=stream.read(LIMIT)
                latest=None
                for line in tail.splitlines():
                    try:
                        row=json.loads(line)
                        if isinstance(row,dict) and row.get('type')=='event_msg':
                            usage=token_usage(row,'codex')
                            if usage is not None:latest=usage
                    except (ValueError,RecursionError):continue
                if latest is not None:return latest
            except (OSError,ValueError,TypeError,RuntimeError):continue
    except (OSError,ValueError,TypeError,RuntimeError,OverflowError):pass
    return None


USAGE_FIELDS=('input','output','cache_read','cache_write','reasoning','total')


def scoped_usage(value):
    """Validate the bounded numeric aggregate carried in existing local observations."""
    from .events import WORK_ID,GATE_STAGES
    if not isinstance(value,list) or len(value)>8:return []
    result=[]
    for row in value:
        if not isinstance(row,dict) or not isinstance(row.get('work'),str) or not WORK_ID.fullmatch(row['work']):return []
        if row.get('phase') is not None and row.get('phase') not in GATE_STAGES:return []
        if any(row.get(k) is not None and (type(row[k]) is not int or not 0<=row[k]<=10**12) for k in USAGE_FIELDS):return []
        result.append({k:row.get(k) for k in ('work','phase',*USAGE_FIELDS)})
    return result


def usage_intervals(event, previous, agent):
    """Attribute only contiguous complete cumulative samples within one explicit scope.

    Boundary changes, missing metrics, partial transcripts and counter resets do
    not allocate a session lifetime to a Work Item. The result is observed deltas,
    never a claim of complete Work/phase accounting.
    """
    from .events import token_usage,observed_gate_work
    if previous.get('session_id') != event.get('session_id'):
        return []
    old=token_usage(previous,agent);new=token_usage(event,agent)
    scopes=scoped_usage(previous.get('usage_scopes'))
    a=observed_gate_work(previous);b=observed_gate_work(event)
    if not old or not new or not old['cumulative'] or not new['cumulative'] or old['partial'] or new['partial'] or not a or a!=b:
        return scopes
    if new['input']<old['input'] or new['output']<old['output'] or new['total']<old['total']:return scopes
    delta={k:new[k]-old[k] if new.get(k) is not None and old.get(k) is not None and new[k]>=old[k] else None for k in USAGE_FIELDS}
    row=next((r for r in scopes if (r['work'],r['phase'])==(b['work'],b.get('phase'))),None)
    if row is None:
        if len(scopes)>=8:return scopes # bounded retention; UI explicitly labels the observed subset
        row={'work':b['work'],'phase':b.get('phase'),**delta};scopes.append(row)
    else:
        for k in USAGE_FIELDS:row[k]=row[k]+delta[k] if row.get(k) is not None and delta[k] is not None else None
    return scopes
