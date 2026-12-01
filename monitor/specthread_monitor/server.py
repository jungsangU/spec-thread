"""Local, read-only HTTP entry point. Governance never starts it; explicit user product management may."""
import argparse
import hmac
import json
import os
import secrets
import stat
import subprocess
import time
import webbrowser
from contextlib import ExitStack
from http.server import BaseHTTPRequestHandler, HTTPServer
from importlib.resources import files
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .events import collect
from .metrics import dashboard, test_report
from .reader import set_office_role
from .observe import diff, project_path, snapshot
from .project_events import configured_agent, read as read_project_events

ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/details.js": ("details.js", "text/javascript; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/office-characters.webp": ("office-characters.webp", "image/webp"),
    "/office-night.webp": ("office-night.webp", "image/webp"),
}


def read_artifact(root, name, artifacts):
    if not any(row["path"] == name and row["present"] for row in artifacts):
        raise ValueError("Unknown artifact")
    path = project_path(root, name)
    if path != root / name:
        raise ValueError("Artifact must be a regular project file")
    limit = 96 * 1024
    if os.name == "nt":
        before = path.stat(follow_symlinks=False)
        if not stat.S_ISREG(before.st_mode) or before.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("Artifact must be a regular file")
        with path.open("rb") as file:
            opened = os.fstat(file.fileno())
            if not os.path.samestat(before, opened) or project_path(root, name) != path:
                raise ValueError("Artifact path changed")
            return artifact_text(file.read(limit + 1), limit)
    parts = path.relative_to(root).parts
    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    with ExitStack() as handles:
        parent = os.open(root, directory_flags)
        handles.callback(os.close, parent)
        for part in parts[:-1]:
            parent = os.open(part, directory_flags, dir_fd=parent)
            handles.callback(os.close, parent)
        descriptor = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        with os.fdopen(descriptor, "rb") as file:
            if not stat.S_ISREG(os.fstat(file.fileno()).st_mode):
                raise ValueError("Artifact must be a regular file")
            return artifact_text(file.read(limit + 1), limit)


def artifact_text(text, limit):
    if b"\0" in text:
        raise ValueError("Artifact must be text")
    return {"text": text[:limit].decode("utf-8", errors="replace"), "truncated": len(text) > limit}


def session_gates(items, sessions):
    """Combine observed user-review signals with exactly linked Core gates."""
    by_id = {item["id"]: item for item in items}
    matched = {}
    attention = []
    for session in reversed(sessions):
        if session["state"] != "ended" and session.get("kind") in (
                "permission_requested", "input_requested", "turn_completed", "turn_failed", "turn_interrupted"):
            attention.append({"work": None, "agent": session["agent"], "session": session["session"],
                              "gates": [{"id": "사용자 응답·결과 확인", "status": "REVIEW"}]})
        link = session.get("gate_work") or {}
        work_id = link.get("work")
        phase = link.get("phase")
        if work_id in matched or session["state"] in ("ended", "quiet"):
            continue
        item = by_id.get(work_id)
        if not item or item["status"] in ("completed", "failed"):
            continue
        gates = [
            {"id": gate["id"], "status": gate["current"]}
            for gate in item["gates"] if gate["required"] and (
                (phase and phase in gate["stages"] and gate["current"] != "PASS")
                or (not phase and gate["current"] in ("FAIL", "UNKNOWN", "STALE"))
            )
        ]
        if not gates and item["gate_issue"]:
            gates = [{"id": "Gate 검토", "status": "REVIEW"}]
        if gates:
            matched[work_id] = {"work": work_id, "agent": session["agent"], "session": session["session"], "gates": gates}
    linked = {(row["agent"], row["session"]) for row in matched.values()}
    return list(matched.values()) + [row for row in attention if (row["agent"], row["session"]) not in linked]


def connect_sessions(baseline, sessions):
    """Annotate explicit observations; never infer ownership from concurrent files."""
    works = {item["id"]: item for item in baseline.get("items", [])}
    features = {feature["id"]: feature for feature in baseline.get("features", [])}
    active_works=[item for item in works.values() if item.get('status')=='in_progress']
    current_sessions=[session for session in sessions if session.get('state')!='ended']
    project_topic=None
    if len(active_works)==1 and len(current_sessions)==1:
        candidate=active_works[0]
        project_topic=(candidate.get('request_context',{}).get('objective') or
                       candidate.get('development_context',{}).get('changes') or
                       ' · '.join(features[id]['name'] for id in candidate.get('declared_features',[]) if id in features)) or None
    for session in sessions:
        link = session.get("gate_work") or {}
        work = works.get(link.get("work"))
        scope = (work.get("actual_features") or work.get("declared_features") or []) if work else []
        session["context"] = {
            "work": link.get("work"), "directory": session.get("directory"),
            "project_topic": project_topic if not link.get('work') and session in current_sessions else None,
            "request":work.get("request_context",{}) if work else {},
            "outcome":work.get("development_context",{}) if work else {},
            "status":work.get("status") if work else None,
            "elapsed_seconds":work.get("elapsed_seconds") if work else None,
            "verification_seconds":work.get("verification_seconds") if work else None,
            "developer":work.get("developer") if work else None,
            "features": [features[id]["name"] if id in features else id for id in scope],
            "feature_ids": scope,
            "spec_paths": [features[id]["spec_path"] for id in scope if id in features and "spec_path" in features[id]],
            "activity": session.get("activity"),
            "gates": [{"id": gate["id"], "status": gate["current"] or gate["recorded"]}
                      for gate in work.get("gates", []) if gate["required"] and gate["current"] != "PASS"] if work and work["status"] not in ("completed", "failed") else [],
        }


class MonitorServer(HTTPServer):
    def __init__(self, root, sources, port, idle_seconds=900):
        super().__init__(("127.0.0.1", port), Handler)
        self.root = root.resolve()
        self.sources = sources
        self.idle_seconds = idle_seconds
        self.token = secrets.token_urlsafe(24)
        self.cached = None
        self.cached_at = float("-inf")

    @property
    def authority(self):
        return f"127.0.0.1:{self.server_port}"

    def workspace_list(self):
        from sdd_core.workspaces import registry, reference
        result=[]
        try:
            for identifier,row in list(registry(self.root)['items'].items())[:100]:
                try:
                    if row['state'] in ('integrated','discarded'):continue
                    root=Path(row[row.get('active_scope','workspace')]);reference(root)
                    from sdd_core.records import read_document
                    work=next(item for item in read_document(root,'work-items.yaml')['work_items'] if item['id']==identifier)
                    names={item['id']:item['name'] for item in read_document(root,'features.yaml')['features']}
                    title=' · '.join(names.get(id,id) for id in (work['actual_features'] or work['declared_features'])) or 'Discovery 진행 중'
                    result.append({'id':identifier,'title':title,'work_status':work['status'],'state':row['state'],'candidate_available':Path(row['candidate']).is_dir(),'active_scope':row.get('active_scope','workspace'),
                                   'wait_seconds':row.get('wait_seconds'), 'reason':row.get('reason')})
                except (OSError,ValueError,KeyError,TypeError,StopIteration):continue
        except (OSError,ValueError,KeyError,TypeError):pass
        return result

    def workspace_root(self, identifier, scope='workspace'):
        from sdd_core.workspaces import registry, reference
        if scope not in ('workspace','candidate'):raise ValueError('허용하지 않는 관측 범위')
        row=registry(self.root)['items'].get(identifier)
        if not row or row['state'] in ('integrated','discarded'):raise ValueError('등록된 활성 Workspace가 아닙니다')
        root=Path(row[scope]);ref=reference(root)
        if ref['origin']!=str(self.root.resolve()):raise ValueError('다른 프로젝트 Workspace')
        return root

    def workspace_snapshot(self, identifier, scope='workspace'):
        root=self.workspace_root(identifier,scope)
        data=snapshot(root,git_enabled=False)
        from copy import deepcopy
        activity=deepcopy(self.get_snapshot()['activity'])
        activity['sessions']=[session for session in activity['sessions'] if session.get('workspace')==identifier]
        activity['events']=[event for event in activity['events'] if event.get('workspace')==identifier]
        connect_sessions(data['baseline'],activity['sessions'])
        activity['session_gates']=session_gates(data['baseline'].get('items',[]),activity['sessions'])
        return {**data,'activity':activity,'root':self.root.name+' / '+identifier[:8]+' / '+scope,
                'metrics':dashboard(data['baseline'],test_report(root)),
                'workspace_context':{'id':identifier,'scope':scope,'published':False}}

    def get_snapshot(self):
        if time.monotonic() - self.cached_at >= 2:
            data = snapshot(self.root)
            agent = configured_agent(self.root)
            activity = collect(self.root, self.sources, read_project_events(self.root),
                               idle_seconds=self.idle_seconds, project_configured=agent is not None)
            # Native project Hooks need not include provider usage. Fill missing
            # counters from this exact session's verified local rollout only.
            from .telemetry import codex_usage
            for session in activity['sessions']:
                if session['agent']!='codex' or session.get('usage') is not None:continue
                roots=[self.root]
                if session.get('workspace'):
                    try:roots.append(self.workspace_root(session['workspace']))
                    except (OSError,ValueError,KeyError):pass
                usage=codex_usage(session['session'],roots)
                if usage is not None:session['usage']=usage
            connect_sessions(data["baseline"], activity["sessions"])
            activity["project_agent"] = agent
            activity["session_gates"] = session_gates(data["baseline"].get("items", []), activity["sessions"])
            self.cached = {**data, "workspaces": self.workspace_list(), "activity": activity,
                           "metrics": dashboard(data["baseline"], test_report(self.root))}
            self.cached_at = time.monotonic()
        from sdd_core.office import active_role
        return {**self.cached,"office_roles":{role:active_role(self.root,role) for role in ("reader","ceo")}}


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(3)
        super().setup()

    def log_message(self, *_args):
        pass

    def send_bytes(self, code, body, mime):
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; "
                         "style-src 'self'; img-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, code, data):
        self.send_bytes(code, json.dumps(data, ensure_ascii=True).encode(), "application/json")

    def do_POST(self):
        if self.path not in ("/api/reader", "/api/ceo"):
            self.send_json(405, {"error": "지원하지 않는 요청"})
            return
        supplied = self.headers.get("X-Monitor-Token", "").encode()
        if (self.headers.get("Host") != self.server.authority
                or self.headers.get("Origin") != f"http://{self.server.authority}"
                or not hmac.compare_digest(supplied, self.server.token.encode())):
            self.send_json(403, {"error": "관리자 모드 변경 권한이 없습니다"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 16:
                raise ValueError
            enabled = json.loads(self.rfile.read(length))
            if type(enabled) is not bool:
                raise ValueError
            if enabled and not configured_agent(self.server.root):
                self.send_json(409, {"error": "프로젝트 Monitor Hook을 먼저 설치하세요"})
                return
            set_office_role(self.server.root, self.path.rsplit("/", 1)[1], enabled)
        except (OSError, ValueError):
            self.send_json(400, {"error": "관리자 모드를 변경할 수 없습니다"})
            return
        self.send_json(200, {"enabled": enabled})

    def do_GET(self):
        if self.headers.get("Host") != self.server.authority:
            self.send_json(403, {"error": "허용하지 않는 주소"})
            return
        try:
            url = urlsplit(self.path)
        except ValueError:
            self.send_json(400, {"error": "잘못된 주소"})
            return
        if url.path in ASSETS:
            name, mime = ASSETS[url.path]
            self.send_bytes(200, files("specthread_monitor").joinpath("ui", name).read_bytes(), mime)
            return
        supplied = self.headers.get("X-Monitor-Token", "").encode()
        if not hmac.compare_digest(supplied, self.server.token.encode()):
            self.send_json(403, {"error": "실행 시 표시된 링크를 열어 주세요"})
            return
        if url.path == "/api/snapshot":
            self.send_json(200, self.server.get_snapshot())
        elif url.path == '/api/workspace':
            try:
                query=parse_qs(url.query,max_num_fields=2,strict_parsing=True)
                identifier,=query['id'];scope,=query.get('scope',['workspace'])
                content=self.server.workspace_snapshot(identifier,scope)
            except (ValueError,KeyError,OSError,TypeError):self.send_json(400,{'error':'등록 Workspace만 조회할 수 있습니다'})
            else:self.send_json(200,content)
        elif url.path == "/api/artifact":
            try:
                query = parse_qs(url.query, max_num_fields=3, strict_parsing=True)
                name, = query["path"]
                if 'workspace' in query:
                    identifier,=query['workspace'];scope,=query.get('scope',['workspace'])
                    root=self.server.workspace_root(identifier,scope)
                    artifacts=self.server.workspace_snapshot(identifier,scope)['artifacts']
                else:root=self.server.root;artifacts=self.server.get_snapshot()['artifacts']
                content = read_artifact(root, name, artifacts)
            except (ValueError, KeyError, OSError):
                self.send_json(400, {"error": "이 산출물의 텍스트를 읽을 수 없습니다"})
            else:
                self.send_json(200, content)
        elif url.path == "/api/diff":
            try:
                query = parse_qs(url.query, max_num_fields=2, strict_parsing=True)
                name, = query["path"]
                staged, = query["staged"]
                if staged not in ("0", "1"):
                    raise ValueError
                patch = diff(self.server.root, name, staged == "1")
            except (ValueError, KeyError, OSError, subprocess.TimeoutExpired):
                self.send_json(400, {"error": "선택한 변경의 diff를 읽을 수 없습니다"})
            else:
                self.send_json(200, {"patch": patch})
        else:
            self.send_json(404, {"error": "알 수 없는 경로"})


def serve_dashboard(root, sources, port, *, browser=False, idle_seconds=900):
    with MonitorServer(root, sources, port, idle_seconds) as server:
        url = f"http://{server.authority}/#token={server.token}"
        print(url, flush=True)
        agent = configured_agent(server.root)
        if agent:
            print(f'이 창을 켜 두고 같은 프로젝트의 다른 터미널에서 {agent}를 실행하세요.', flush=True)
        if browser:
            try:
                webbrowser.open(url)
            except (OSError, webbrowser.Error):
                pass
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Open a local, read-only SpecThread dashboard")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--launcher", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--record-event", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--session-idle-seconds", type=int, default=900)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--session", action="store_true")
    modes.add_argument("--dashboard-only", action="store_true")
    browser = parser.add_mutually_exclusive_group()
    browser.add_argument("--open-browser", action="store_true")
    browser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--codex-events", action="append", type=Path, default=[])
    parser.add_argument("--claude-events", action="append", type=Path, default=[])
    args = parser.parse_args(argv)
    if args.record_event:
        from .session import record_event
        record_event()
        return 0
    if not 10 <= args.session_idle_seconds <= 86400:
        parser.error("--session-idle-seconds must be between 10 and 86400")
    root = args.root.resolve()
    if not root.is_dir():
        parser.error("--root must be a directory")
    sources = [(agent, path.resolve()) for agent, paths in (
        ("codex", args.codex_events), ("claude", args.claude_events),
    ) for path in paths]
    if len(sources) + args.session > 10:
        parser.error("at most 10 event sources are supported")
    if args.session:
        from .session import run_session
        return run_session(root, args.port, sources, browser=not args.no_browser, idle_seconds=args.session_idle_seconds)
    return serve_dashboard(root, sources, args.port,
                           browser=args.open_browser or (args.launcher and not args.no_browser),
                           idle_seconds=args.session_idle_seconds)

if __name__ == "__main__":
    raise SystemExit(main())
