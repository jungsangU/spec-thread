"""Normalize explicitly selected agent event streams. Never retain raw payloads."""
from collections import deque
import json
import os
from pathlib import Path
import time
import re
import shlex

from .observe import project_path, safe_file

TAIL_BYTES = 256 * 1024
MAX_EVENTS = 100
IDENTIFIER = re.compile(r"[a-zA-Z0-9_-]{1,128}")

WORK_ID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}")
# Both the pinned interpreter and project runner can be absolute Windows/POSIX
# paths. Match the runner directory boundary, never arbitrary script names.
PYTHON_EXEC = r"(?:[\"'][^\"'\r\n]*[/\\]python(?:3(?:\.\d+)?)?(?:\.exe)?[\"']|(?:[^\s\"']*[/\\])?python(?:3(?:\.\d+)?)?(?:\.exe)?|py(?:\s+-3)?)"
CORE_PREFIX = (r"^\s*" + PYTHON_EXEC + r"\s+(?:(?:-I|-X\s+utf8)\s+)*" +
               r"(?:[\"'][^\"'\r\n]*[/\\]\.specify[/\\]sdd-core[\"']|[\"']?\.specify[/\\]sdd-core[\"']?|[^\s\"']*[/\\]\.specify[/\\]sdd-core)\s+")
# The public Core's global --root belongs before its command. Preserve quoted paths.
CORE_PREFIX += r"(?:--root\s+(?:\"[^\"\r\n]+\"|'[^'\r\n]+'|[^\s]+)\s+)?"
GATE_COMMAND = re.compile(CORE_PREFIX + r"(stage-check|gates|gate-run|gate-refresh|transition|complete|status|develop-prepare|develop-finish|develop-run)\s+([\da-f-]{36})(?=\s|$)")

GATE_STAGES = {"develop", "verify", "complete"}


def observed_gate_work(raw):
    saved = raw.get("gate_work")
    if isinstance(saved, dict):
        work, phase = saved.get("work"), saved.get("phase")
        if isinstance(work, str) and WORK_ID.fullmatch(work) and (phase is None or (isinstance(phase, str) and phase in GATE_STAGES)):
            return {"work": work, "phase": phase}
    if raw.get("hook_event_name") in ("PreToolUse", "PostToolUse") and raw.get("tool_name") in ("Bash", "PowerShell", "exec_command"):
        detail = raw.get("tool_input")
    elif raw.get("type") in ("item.started", "item.completed"):
        detail = raw.get("item")
        if not isinstance(detail, dict) or detail.get("type") != "command_execution":
            return None
    else:
        return None
    command = (detail.get("command") or detail.get("cmd")) if isinstance(detail, dict) else None
    if not isinstance(command, str) or len(command) > 65536:
        return None
    # Only inspect the invocation line. A JSON heredoc body can contain arbitrary
    # punctuation without turning its first Core invocation into another command.
    lines=command.splitlines()
    while lines and not lines[0].strip():lines.pop(0)
    if not lines:return None
    command=re.sub(r"^\s*&\s+", "", lines[0], count=1)
    if re.search(r"[;|&\x60]|\$\(", command):return None
    if len(lines)>1:
        heredoc=re.search(r"<<(-?)\s*(['\"]?)([A-Za-z_][A-Za-z_0-9]*)\2\s*$",command)
        if not heredoc:return None
        ending=next((index for index,line in enumerate(lines[1:],1)
                     if (line.lstrip('\t') if heredoc[1] else line)==heredoc[3]),None)
        if ending is None or any(line.strip() for line in lines[ending+1:]):return None
    match = GATE_COMMAND.match(command)
    if not match or not WORK_ID.fullmatch(match[2]):
        if raw.get('hook_event_name')=='PostToolUse' and re.match(CORE_PREFIX + r'develop-enter(?=\s|$)',command):
            response=raw.get('tool_response')
            output=response.get('stdout') if isinstance(response,dict) else response
            if isinstance(output,str) and len(output)<=65536:
                try:
                    value=json.loads(output)
                    work=value.get('work_item') if isinstance(value,dict) else None
                    if isinstance(work,str) and WORK_ID.fullmatch(work):return {'work':work,'phase':None}
                except (ValueError,RecursionError):pass
        return None
    args = command[match.end():].split()
    phase = args[0] if match[1] == "stage-check" and args and args[0] in GATE_STAGES else None
    return {"work": match[2], "phase": phase}


ACTIVITY_KINDS = {"verification", "build", "editing", "reading", "command", "review"}
OBSERVED_TOOLS = {"Bash", "PowerShell", "Edit", "Write", "MultiEdit", "Read", "apply_patch", "exec_command"}


def observed_activity(root, raw):
    """Keep categories and validated relative paths, never command/prompt text."""
    saved = raw.get("activity")
    if isinstance(saved, dict) and saved.get("kind") in ACTIVITY_KINDS:
        result = {"kind": saved["kind"]}
        path = normalized_path(root, saved.get("path"))
        if path:
            result["path"] = path
        gate = saved.get("gate")
        if isinstance(gate, str) and re.fullmatch(r"[a-zA-Z0-9_.-]{1,100}", gate):
            result["gate"] = gate
        return result
    if raw.get("type") == "item.completed" and isinstance(raw.get("item"), dict) and raw["item"].get("type") == "file_change":
        paths = [normalized_path(root, entry.get("path")) for entry in raw["item"].get("changes", [])[:30] if isinstance(entry, dict)]
        paths = [path for path in paths if path]
        return {"kind": "editing", **({"path": paths[0]} if paths else {})}
    tool = raw.get("tool_name")
    detail = raw.get("tool_input")
    if raw.get("type") in ("item.started", "item.completed"):
        detail = raw.get("item")
        if not isinstance(detail, dict) or detail.get("type") != "command_execution":
            return None
        tool = "Bash"
    if tool not in OBSERVED_TOOLS:
        return None
    detail = detail if isinstance(detail, dict) else {}
    result = {"kind": "reading" if tool == "Read" else "editing" if tool in (
        "Edit", "Write", "MultiEdit", "apply_patch") else "command"}
    filename = detail.get("file_path")
    if isinstance(filename, str) and not Path(filename).is_absolute():
        directory = observed_directory(root, raw)
        filename = str(root / directory / filename) if directory is not None else None
    path = normalized_path(root, filename)
    if path:
        result["path"] = path
    command = detail.get("command")
    if isinstance(command, str) and len(command) <= 4096:
        match = GATE_COMMAND.match(command)
        if match and observed_gate_work(raw):
            result["kind"] = "verification" if match[1] in ("stage-check", "gate-run", "gate-refresh") else "review"
            args = command[match.end():].split()
            if match[1] == "gate-run" and args and re.fullmatch(r"[a-zA-Z0-9_.-]{1,100}", args[0]):
                result["gate"] = args[0]
        elif re.match(r"^\s*(?:pytest\b|python(?:3(?:\.\d+)?)?\s+-m\s+(?:pytest|unittest)\b|npm\s+(?:test\b|run\s+test\b)|(?:cargo|go|dotnet)\s+test\b|node\s+--test\b)", command):
            result["kind"] = "verification"
            try:
                for token in shlex.split(command):
                    candidate = token.partition("::")[0]
                    if token.startswith("-") or "test" not in candidate.lower():
                        continue
                    directory = observed_directory(root, raw)
                    if directory is not None and not Path(candidate).is_absolute():
                        candidate = str(root / directory / candidate)
                    path = normalized_path(root, candidate)
                    if path and project_path(root, path).is_file():
                        result["path"] = path
                        break
            except ValueError:
                pass
        elif re.match(r"^\s*(?:npm\s+run\s+build\b|(?:cargo|dotnet)\s+build\b)", command):
            result["kind"] = "build"
    return result


def observed_directory(root, raw):
    saved = raw.get("directory")
    if saved == ".":
        return "."
    if saved is not None:
        return normalized_path(root, saved)
    cwd = raw.get("cwd")
    detail = raw.get("tool_input")
    if isinstance(detail, dict):
        workdir = detail.get("workdir") or detail.get("cwd")
        if isinstance(workdir, str) and isinstance(cwd, str):
            directory = Path(workdir) if Path(workdir).is_absolute() else Path(cwd) / workdir
            if directory.resolve() == root:
                return "."
            return normalized_path(root, str(directory))
    if isinstance(cwd, str) and Path(cwd).is_absolute():
        try:
            return Path(cwd).resolve().relative_to(root).as_posix()
        except (OSError, ValueError):
            pass
    return None


def recent_lines(path):
    if not safe_file(path, float("inf")).is_file():
        return b"", []
    with path.open("rb") as source:
        identity = os.fstat(source.fileno()).st_ino
        size = source.seek(0, 2)
        offset = max(size - TAIL_BYTES, 0)
        head = b""
        if offset:
            source.seek(0)
            head = source.readline(8192)
            source.seek(offset - 1)
            partial = source.read(1) != b"\n"
        else:
            source.seek(0)
            partial = False
        rows = []
        for index, line in enumerate(source.read(TAIL_BYTES).split(b"\n")[:-1]):
            if not partial or index:
                rows.append((identity, offset, line))
            offset += len(line) + 1
    return head, rows


def normalized_path(root, value):
    if not isinstance(value, str) or len(value) > 512:
        return None
    path = Path(value)
    if path.is_absolute():
        try:
            value = path.resolve().relative_to(root).as_posix()
        except (OSError, ValueError, RuntimeError):
            return None
    try:
        project_path(root, value)
    except (OSError, ValueError):
        return None
    return value


def codex_event(root, raw, session):
    kind = raw.get("type")
    payload=raw.get('payload') if isinstance(raw.get('payload'),dict) else {}
    if kind=='session_meta':
        try:
            if Path(payload.get('cwd','')).resolve()!=root:return None,None,[]
        except (ValueError,OSError):return None,None,[]
        return payload.get('id'),'session_started',[]
    if kind=='event_msg':
        event={'task_started':'turn_started','task_complete':'turn_completed','turn_aborted':'turn_interrupted'}.get(payload.get('type'))
        return session,event,[]
    if kind == "thread.started":
        return raw.get("thread_id"), "session_started", []
    if kind in ("turn.started", "turn.completed", "turn.failed"):
        return session, kind.replace(".", "_"), []
    item = raw.get("item")
    if kind not in ("item.started", "item.completed") or not isinstance(item, dict):
        return session, None, []
    if kind == "item.started":
        return session, "tool_started" if item.get("type") == "command_execution" else None, []
    if item.get("type") == "file_change":
        if item.get("status") == "failed":
            return session, "file_change_failed", []
        paths = [normalized_path(root, entry.get("path")) for entry in item.get("changes", [])[:30]
                 if isinstance(entry, dict)]
        return session, "file_change", [path for path in paths if path]
    if item.get("type") == "command_execution":
        return session, {"failed": "command_failed", "declined": "command_declined"}.get(
            item.get("status"), "command_completed"), []
    return session, None, []


def hook_event(root, raw, agent):
    session = raw.get("session_id")
    cwd = raw.get("cwd")
    if not isinstance(cwd, str) or not Path(cwd).is_absolute():
        return session, None, []
    try:
        directory = Path(cwd).resolve()
        if not directory.is_relative_to(root):
            return session, None, []
        candidate = directory
        while candidate != root:
            if (candidate / ".specify/spec-thread.json").is_file():
                return session, None, []
            candidate = candidate.parent
    except (OSError, ValueError, RuntimeError):
        return session, None, []
    hook = raw["hook_event_name"]
    if agent == "claude" and hook == "PostToolUse" and raw.get("tool_name") in ("Edit", "Write", "MultiEdit"):
        parameters = raw.get("tool_input")
        filename = parameters.get("file_path") if isinstance(parameters, dict) else None
        if isinstance(filename, str) and filename:
            filename = str(directory / filename)
        path = normalized_path(root, filename)
        return session, "file_change" if path else "tool_completed", [path] if path else []
    if hook == "Notification":
        return session, "input_requested" if raw.get("notification_type") in (
            "permission_prompt", "idle_prompt", "elicitation_dialog") else None, []
    if hook == "PreToolUse":
        tool = raw.get("tool_name", "")
        return session, "input_requested" if isinstance(tool, str) and (
            tool.rsplit(".", 1)[-1] in ("AskUserQuestion", "ExitPlanMode", "request_user_input")
            or tool.endswith("__request_user_input")
        ) else ("tool_started" if tool in OBSERVED_TOOLS else None), []
    kind = {"SessionStart": "session_started", "SessionEnd": "session_ended",
            "Stop": "turn_completed", "PostToolUse": "tool_completed", "UserPromptSubmit": "turn_started", "Interrupt": "turn_interrupted",
            "PermissionRequest": "permission_requested"}.get(hook)
    return session, kind, []


def claude_event(root, raw):
    session = raw.get("session_id")
    if raw.get("type") == "system" and raw.get("subtype") == "init":
        if raw.get("cwd") and raw["cwd"] != str(root):
            return None, None, []
        return session, "session_started", []
    if raw.get("type") == "result":
        return session, "turn_failed" if raw.get("is_error") else "turn_completed", []
    return session, None, []


def token_usage(raw, agent):
    if agent=='claude' and raw.get('type') not in (None,'result'):return None
    message=raw.get('message') if isinstance(raw.get('message'),dict) else {}
    value=raw.get('usage') or message.get('usage')
    cumulative=raw.get("usage_cumulative") is True
    payload=raw.get('payload',{})
    if isinstance(payload,dict) and payload.get('type')=='token_count':
        info=payload.get('info') if isinstance(payload.get('info'),dict) else {}
        value=info.get('total_token_usage');cumulative=True
    if not isinstance(value,dict):return None
    def number(name):
        v=value.get(name)
        return v if type(v) is int and 0<=v<=10**12 else None
    input=number('input_tokens');output=number('output_tokens')
    if input is None or output is None:return None
    cache_read=number('cache_read_input_tokens')
    if cache_read is None:cache_read=number('cached_input_tokens')
    cache_write=number('cache_creation_input_tokens')
    if cache_write is None:cache_write=number('cache_write_input_tokens')
    reasoning=number('reasoning_output_tokens')
    if reasoning is None:reasoning=number('reasoning_tokens')
    total=number('total_tokens') if agent=='codex' else None
    if total is None:total=input+output+((cache_read or 0)+(cache_write or 0) if agent=='claude' else 0)
    return {'input':input,'output':output,'cache_read':cache_read,'cache_write':cache_write,
            'reasoning':reasoning,'total':total,'cumulative':cumulative,
            'partial':raw.get('usage_partial') is True or (agent=='claude' and (cache_read is None or cache_write is None)),
            'semantics':'cache is separate input; reasoning unavailable unless supplied' if agent=='claude' else 'cached input is a subset of input; reasoning is a subset of output'}


def collect(root, sources, project_rows=(), *, idle_seconds=900, project_configured=False):
    events = deque(maxlen=MAX_EVENTS)
    sessions = {}
    gate_work = {}
    contexts = {}
    errors = []
    usage_seen=set()
    governance_events=[]
    def observe_usage(agent,identifier,raw,identity):
        if not isinstance(identifier,str) or not IDENTIFIER.fullmatch(identifier):return
        usage=token_usage(raw,agent)
        unique=(agent,identifier,raw.get("uuid") or identity)
        if usage is None or unique in usage_seen:return
        usage_seen.add(unique);context=contexts.setdefault((agent,identifier),{})
        previous=context.get("usage")
        if usage["cumulative"] or previous is None:context["usage"]=usage
        elif not previous.get("cumulative"):
            for name in ("input","output","cache_read","cache_write","reasoning","total"):
                previous[name]=previous[name]+usage[name] if previous.get(name) is not None and usage.get(name) is not None else None
    for source_number, (agent, file) in enumerate(sources[:10]):
        try:
            head, lines = recent_lines(file)
        except (OSError, ValueError):
            errors.append(agent)
            continue
        session = None
        rejected_stream = set()
        for identity, offset, line in ([(-1, -1, head)] if head else []) + lines:
            try:
                raw = json.loads(line)
                if not isinstance(raw, dict):
                    continue
                if isinstance(raw.get("hook_event_name"), str):
                    event_session, kind, paths = hook_event(root, raw, agent)
                elif agent == "codex":
                    session, kind, paths = codex_event(root, raw, session)
                    event_session = session
                else:
                    origin = raw.get("session_id")
                    if (isinstance(origin, str) and raw.get("type") == "system"
                            and raw.get("subtype") == "init" and raw.get("cwd")
                            and raw["cwd"] != str(root)):
                        rejected_stream.add(origin)
                    event_session, kind, paths = claude_event(root, raw)
                    if isinstance(event_session, str) and event_session in rejected_stream:
                        continue
                observe_usage(agent,event_session,raw,f"{file}:{identity}:{offset}")
                if offset == -1 or not kind or not isinstance(event_session, str) or not IDENTIFIER.fullmatch(event_session):
                    continue
                event = {"agent": agent, "session": event_session, "kind": kind, "paths": paths,
                         "id": f"{source_number}:{identity}:{offset}:{event_session}:{kind}"}
                event["directory"] = observed_directory(root, raw)
                event["activity"] = observed_activity(root, raw)
                events.append(event)
                key = (agent, event_session)
                context = contexts.setdefault(key, {})
                context.update({k: v for k, v in {"directory": event["directory"], "activity": event["activity"]}.items() if v is not None})
                work = observed_gate_work(raw)
                if work:
                    gate_work[key] = work
                sessions.pop(key, None)
                sessions[key] = event
                if len(sessions) > MAX_EVENTS:
                    del sessions[next(iter(sessions))]
            except (OSError, ValueError, TypeError, RecursionError):
                continue
    current = time.time()
    for identity, raw in project_rows:
        core=raw.get('core_event')
        if isinstance(core,dict) and isinstance(core.get('work'),str) and WORK_ID.fullmatch(core['work']):
            governance_events.append({k:v for k,v in core.items() if k in ('work','status','action','gate','phase') and isinstance(v,str) and len(v)<=100})
        agent = raw["agent"]
        observe_usage(agent,raw.get("session_id"),raw,identity)
        session, kind, paths = hook_event(root, raw, agent)
        observed_at = raw.get("observed_at")
        if not kind or not isinstance(session, str) or not IDENTIFIER.fullmatch(session):
            continue
        if not isinstance(observed_at, (int, float)) or not 0 < observed_at <= current + 60:
            continue
        event = {"agent": agent, "session": session, "kind": kind, "paths": paths,
                 "id": f"project:{identity}", "observed_at": observed_at}
        event["directory"] = observed_directory(root, raw)
        event["activity"] = observed_activity(root, raw)
        events.append(event)
        key = (agent, session)
        context = contexts.setdefault(key, {})
        from .telemetry import scoped_usage
        scopes=scoped_usage(raw.get('usage_scopes'))
        if scopes:context['usage_scopes']=scopes
        counts=raw.get('observed_counts')
        if isinstance(counts,dict):
            context['execution_metrics']={k:v for k,v in counts.items() if k in ('read_calls','bash_calls','core_calls','user_turns','subagent_calls') and type(v) is int and 0<=v<=10**12}
            context['execution_metrics'].update(model_calls=None,average_input_context=None,compactions=None)
        workspace=raw.get('workspace')
        if isinstance(workspace,str) and WORK_ID.fullmatch(workspace):
            context['workspace']=workspace;event['workspace']=workspace
        else:context.pop('workspace',None)
        context.update({k: v for k, v in {"directory": event["directory"], "activity": event["activity"]}.items() if v is not None})
        work = observed_gate_work(raw)
        if work:
            gate_work[key] = work
        sessions.pop(key, None)
        sessions[key] = event
    recent = list(sessions.values())[-MAX_EVENTS:]
    for session in recent:
        observed_at = session.get("observed_at")
        if session["kind"] == "session_ended":
            state = "ended"
        elif observed_at is None:
            state = "unknown"
        elif current - observed_at > idle_seconds:
            state = "quiet"
        elif session["kind"] in ("turn_started", "tool_started", "tool_completed", "file_change"):
            state = "working"
        else:
            state = "recent"
        session.update(contexts.get((session["agent"], session["session"]), {}))
        session["state"] = state
        session["gate_work"] = gate_work.get((session["agent"], session["session"]))
    return {"events": list(events), "sessions": recent, "governance_events":governance_events[-100:],
            "errors": errors, "configured": bool(sources) or project_configured or bool(project_rows)}
