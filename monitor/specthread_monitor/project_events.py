"""Local observation history shared by independently opened project sessions."""
import base64
import json
import os
import secrets
import time

from sdd_core.office import location

LIMIT = 256
RETENTION = 7 * 24 * 60 * 60


def event_paths(folder):
    paths = []
    for path in folder.glob("*.json"):
        try:
            if not path.is_symlink() and path.is_file():
                paths.append((path.stat().st_mtime, path))
        except OSError:
            continue
    return sorted(paths)


def record(root, agent, event):
    folder = location(root)
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    if folder.is_symlink():
        return
    # Carry only an explicitly observed link for this exact native session. This
    # keeps the link available after the original command leaves the 256-event tail.
    from .events import observed_gate_work, token_usage
    event = dict(event)
    counts={key:0 for key in ("read_calls","bash_calls","core_calls","user_turns","subagent_calls")}
    fresh_usage=token_usage(event,agent) is not None
    needs_work=observed_gate_work(event) is None
    needs_usage=token_usage(event,agent) is None
    session = event.get("session_id")
    if isinstance(session,str):
        for _, previous in reversed(read(root)):
            if previous.get("agent")==agent and previous.get("session_id")==session:
                if event.get("event_id") and event.get("event_id")==previous.get("event_id") and event.get("hook_event_name")==previous.get("hook_event_name"):return
                for key in counts:
                    value=previous.get("observed_counts",{}).get(key)
                    if type(value) is int and 0<=value<10**12:counts[key]=value
                from .telemetry import usage_intervals, scoped_usage
                # Calculate before carrying an old Work link: a missing fresh scope is not proof.
                event["usage_scopes"] = usage_intervals(event,previous,agent) if fresh_usage else scoped_usage(previous.get("usage_scopes"))
                link=observed_gate_work(previous)
                if needs_work and link:
                    event["gate_work"]={"work":link["work"],"phase":None}
                    needs_work=False
                if needs_usage and previous.get('usage_cumulative') is True and token_usage(previous,agent) is not None:
                    event['usage']={key:value for key,value in previous['usage'].items()
                                    if key in ('input_tokens','output_tokens','cached_input_tokens','cache_read_input_tokens','cache_creation_input_tokens','cache_write_input_tokens','total_tokens','reasoning_output_tokens','reasoning_tokens') and type(value) is int and 0<=value<=10**12}
                    event.update(usage_cumulative=True,usage_partial=previous.get('usage_partial') is True)
                    needs_usage=False
                break
    tool=event.get('tool_name','')
    if event.get('hook_event_name')=='PostToolUse':
        if tool=='Read':counts['read_calls']+=1
        if tool in ('Bash','PowerShell','exec_command'):counts['bash_calls']+=1
        if tool in ('Task','Agent','spawn_agent'):counts['subagent_calls']+=1
        if event.get('core_call') is True:counts['core_calls']+=1
    if event.get('hook_event_name')=='UserPromptSubmit':counts['user_turns']+=1
    event['observed_counts']=counts
    event = {**event, "agent": agent, "observed_at": time.time()}
    identifier = f"{time.time_ns()}-{secrets.token_hex(6)}"
    pending = folder / f"{identifier}.tmp"
    with private_file(pending) as stream:
        stream.write(json.dumps(event, ensure_ascii=True).encode())
    pending.replace(folder / f"{identifier}.json")
    deadline = time.time() - RETENTION
    paths = event_paths(folder)
    for _, path in paths[:-LIMIT]:
        path.unlink(missing_ok=True)
    for modified, path in paths[-LIMIT:]:
        if modified < deadline:
            path.unlink(missing_ok=True)


def private_file(path):
    return os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb")


def read(root):
    deadline = time.time() - RETENTION
    rows = []
    for modified, path in event_paths(location(root))[-LIMIT:]:
        if modified < deadline:
            continue
        try:
            with path.open("rb") as stream:
                data = stream.read(4097)
            if len(data) <= 4096:
                raw = json.loads(data)
                if isinstance(raw, dict) and raw.get("agent") in ("codex", "claude"):
                    rows.append((path.stem, raw))
        except (OSError, ValueError, RecursionError):
            continue
    return rows


def configured_agent(root):
    for agent, directory, name in (("codex", ".codex", "hooks.json"), ("claude", ".claude", "settings.local.json")):
        path = root / directory / name
        try:
            if path.is_file() and path.stat().st_size <= 2 * 1024 * 1024:
                config = json.loads(path.read_text(encoding="utf-8"))
                for groups in config.get("hooks", {}).values():
                    for group in groups:
                        for handler in group.get("hooks", []):
                            command = handler.get("command", "")
                            if "-EncodedCommand " in command:
                                command = base64.b64decode(command.split("-EncodedCommand ", 1)[1]).decode("utf-16-le")
                            if "specthread_monitor.session" in command or "specthread_monitor.session" in handler.get("args", []):
                                return agent
        except (OSError, ValueError, TypeError, AttributeError, UnicodeError):
            continue
    return None
