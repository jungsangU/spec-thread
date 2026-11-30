"""Read numeric Claude usage from its own session transcript; never copy messages."""
import json
import os
from pathlib import Path

LIMIT=2*1024*1024


def claude_usage(raw, roots):
    if raw.get('hook_event_name')!='Stop':return None
    name=raw.get('transcript_path');session=raw.get('session_id')
    if not isinstance(name,str) or not isinstance(session,str):return None
    config=Path(os.environ.get('CLAUDE_CONFIG_DIR',Path.home()/'.claude')).expanduser().resolve()
    try:
        path=Path(name).resolve(strict=True)
        if path.name!=session+'.jsonl' or not path.is_relative_to(config/'projects') or not path.is_file():return None
        with path.open('rb') as stream:
            head=stream.read(8192);size=path.stat().st_size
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
        return {'usage':{k:sum(u.get(k,0) for u in messages.values()) for k in keys},'usage_cumulative':True,'usage_partial':size>LIMIT}
    except (OSError,ValueError,TypeError,RuntimeError):return None
