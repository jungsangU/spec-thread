"""Exercise a Core completion, Sync process and Team HTTPS service against real SQLite."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import os
import runpy
import socket
import ssl
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic, sleep

import httpx
import uvicorn

from specthread_team.api import _install_accounts, create_app, create_user
from specthread_team.operations import copy_database
from specthread_team.publications import create_storage, initialize_storage, write_transaction

REPOSITORY = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPOSITORY / "tests"))
from test_lifecycle_gates import A, LifecycleGateTest


def main():
    fixture = LifecycleGateTest()
    fixture.register_fixture_developer = False
    fixture.setUp()
    try:
        fixture.write("specs/a/spec.md", "# a\n[Shared](../../basis.md)\n\n- **FR-001**: 공식 요구사항 확인\n- **SL-001**: 재시도 규칙을 유지\n")
        fixture.write(".specify/baseline/decisions.md", "# 주요 결정\n\n- **D-001**: 중앙 저장소를 분리\n")
        generate = runpy.run_path(str(REPOSITORY / "specthread"))["app_launcher_bytes"]
        launcher = fixture.root / "specthread"
        launcher.write_bytes(generate(Path(sys.executable)))
        launcher.chmod(0o755)
        assert fixture.cli("developer-profile-status")[1].strip() == "null"
        subprocess.run([sys.executable, str(launcher), "profile", "--name", "한별"], check=True, capture_output=True)
        developer = json.loads(fixture.cli("developer-profile-status")[1])["id"]
        request_context = fixture.plan("request.json", {"objective": "발행 검증 parser", "requirements": "FR-001: 요청 당시 요구사항"})
        work = fixture.start("--context", request_context)
        fixture.define(work, [fixture.command_gate()])
        assert fixture.cli("transition", work, "in_progress")[0] == 0
        assert fixture.cli("gate-run", work, "project-tests")[0] == 0
        completion = fixture.plan("team-completion.json", {
            "actual_features": [A],
            "findings": [{"assessment": "SAFE", "evidence": "basis.md"}],
            "evidence": [{"ref": "test-result.txt"}],
            "development_context": {"direction": "검증된 레코드를 별도로 해석", "outcome": "테스트 통과"},
        })
        assert fixture.cli("complete", work, completion)[0] == 0
        status, output, error = fixture.cli("project-id")
        assert status == 0, error
        exercise_server(fixture.root, output.strip(), work, developer, fixture)
    finally:
        fixture.doCleanups()


def exercise_server(project_root, project, work, developer, fixture):
    local_http = os.environ.get("SPECTHREAD_TEAM_TEST_HTTP") == "1"
    with TemporaryDirectory() as directory:
        root = Path(directory)
        cert, key = root / "cert.pem", root / "key.pem"
        if not local_http:
            subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                            "-keyout", str(key), "-out", str(cert), "-days", "1",
                            "-subj", "/CN=localhost", "-addext", "subjectAltName=DNS:localhost"],
                           check=True, capture_output=True)
        database = root / "team.sqlite"
        engine = create_storage(database)
        initialize_storage(engine)
        _install_accounts(engine)
        with write_transaction(engine) as connection:
            pm = create_user(connection, "pm", "temporary-test-password", pm=True)
        engine.dispose()
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
            tls = {} if local_http else {"ssl_certfile": str(cert), "ssl_keyfile": str(key)}
            server = uvicorn.Server(uvicorn.Config(create_app(database, local_http=local_http), host="127.0.0.1",
                                                  port=port, log_level="warning", **tls))
            thread = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
            thread.start()
            try:
                deadline = monotonic() + 10
                while not server.started and thread.is_alive() and monotonic() < deadline:
                    sleep(0.025)
                if not server.started:
                    raise RuntimeError("HTTPS server failed to start")
                url = f"http://127.0.0.1:{port}" if local_http else f"https://localhost:{port}"
                target = f"/api/projects/{project}"
                trust = True if local_http else ssl.create_default_context(cafile=str(cert))
                with httpx.Client(base_url=url, verify=trust) as client:
                    if local_http:
                        assert client.get("/api/session", headers={"Host": "external.example"}).status_code == 400
                    client.post("/api/session", json={"username": "pm", "password": "temporary-test-password"}).raise_for_status()
                    child_env = {**os.environ, "SPEC_THREAD_CACHE": str(root / "client-cache")}
                    if local_http:
                        launcher = project_root / "specthread"
                        connected = subprocess.run([sys.executable, str(launcher), "connect", "--team", url], input="\ntemporary-test-password\n",
                                                   capture_output=True, text=True, encoding="utf-8", timeout=20, env=child_env, cwd=project_root)
                        assert connected.returncode == 0, connected.stderr
                        assert client.post(target + "/connect-local", json={"label": "fixture"}).status_code == 409
                        command = [sys.executable, str(launcher), "publish"]
                    else:
                        client.put(target).raise_for_status()
                        result = client.put(target + f"/publisher/{pm}").raise_for_status().json()
                        token = root / "token"
                        token.write_text(result["token"], encoding="utf-8")
                        token.chmod(0o600)
                        command = [sys.executable, "-m", "specthread_sync.cli", "--project", str(project_root),
                                   "--team", url, "--project-id", project, "--token-file", str(token),
                                   "--pending", str(root / "pending.json"), "--ca", str(cert)]
                    member = client.post("/api/users", json={"username": "developer", "password": "temporary-member-password"}).raise_for_status().json()["id"]
                    client.put(target + f"/members/{member}").raise_for_status()
                    client.put(target + f"/developers/{developer}/{member}").raise_for_status()
                    start = monotonic()
                    first = subprocess.run(command, text=True, capture_output=True, encoding="utf-8", env=child_env, cwd=project_root)
                    first_elapsed = monotonic() - start
                    assert first.returncode == 0, first.stderr
                    rows = client.get(target + "/records", params={"query": "발행 parser"}).raise_for_status().json()
                    assert [row["id"] for row in rows] == [work], rows
                    record = rows[0]["content"]
                    assert record["developer"]["id"] == developer
                    assert record["request_context"]["requirements"] == "FR-001: 요청 당시 요구사항"
                    assert record["development_context"]["direction"] == "검증된 레코드를 별도로 해석"
                    assert rows[0]["publication"]["publisher"] == "pm"
                    assert record["validation"]["status"] == "passed"
                    assert not {"gate_results", "command", "evidence"} & record.keys()
                    assert client.get(target + "/records", params={"query": "재시도 규칙"}).raise_for_status().json()[0]["kind"] == "special_logic"
                    assert client.get(target + "/records", params={"query": "중앙 저장소"}).raise_for_status().json()[0]["kind"] == "decision"
                    unchanged = subprocess.run(command, check=True, text=True, capture_output=True, encoding="utf-8", env=child_env, cwd=project_root)
                    assert unchanged.stdout.strip() == "No changes to publish"
                    # A pending, unconfigured Work must not block completed publication,
                    # overwrite its Feature requirements, or delete decisions/special logic.
                    core = [sys.executable, "-X", "utf8", str(project_root / ".specify/sdd-core"), "--root", str(project_root)]
                    opened = subprocess.run([*core, "start", A], check=True, capture_output=True, text=True, encoding="utf-8", env=child_env)
                    pending_work = opened.stdout.strip()
                    partial = subprocess.run(command, check=True, capture_output=True, text=True, encoding="utf-8", env=child_env, cwd=project_root)
                    assert partial.stdout.strip() == "No changes to publish", partial.stdout
                    assert client.get(target + "/records", params={"query": "재시도 규칙"}).raise_for_status().json()[0]["kind"] == "special_logic"
                    assert client.get(target + "/records", params={"query": "중앙 저장소"}).raise_for_status().json()[0]["kind"] == "decision"
                    from verification_fixture import prepare
                    prepare(project_root, pending_work)
                    fixture.define(pending_work, [fixture.command_gate()])
                    subprocess.run([*core, "transition", pending_work, "in_progress"], check=True, capture_output=True, env=child_env)
                    subprocess.run([*core, "transition", pending_work, "failed"], check=True, capture_output=True, text=True, encoding="utf-8", env=child_env)
                    copy_database(database, root / "backup.sqlite")
                    copy_database(root / "backup.sqlite", root / "recovered.sqlite")
                    recovered = create_storage(root / "recovered.sqlite")
                    try:
                        with recovered.connect() as connection:
                            assert connection.exec_driver_sql("SELECT count(*) FROM publications").scalar_one() == 1
                    finally:
                        recovered.dispose()
                    client.post(target + "/restorations", json={"head": None, "revision": 1}).raise_for_status()
                    assert client.get(target + "/records").raise_for_status().json() == []
                    with httpx.Client(base_url=url, verify=trust) as member_client:
                        member_client.post("/api/session", json={"username": "developer", "password": "temporary-member-password"}).raise_for_status()
                        member_client.put("/api/session/appearance", json={"appearance": 2}).raise_for_status()

                        def read(index):
                            actor = client if index % 2 else member_client
                            started = monotonic()
                            records = actor.get(target + "/records").raise_for_status().json()
                            assert not records or {row["kind"] for row in records} == {"project", "feature", "work_item", "special_logic", "decision"}
                            return (monotonic() - started) * 1000

                        with ThreadPoolExecutor(max_workers=8) as pool:
                            start = monotonic()
                            publication = pool.submit(subprocess.run, command, check=True, capture_output=True, env=child_env, cwd=project_root)
                            samples = list(pool.map(read, range(48)))
                            publication.result()
                            elapsed = monotonic() - start
                    print(json.dumps({"first_publication_s": round(first_elapsed, 3), "concurrent_reads": len(samples),
                                      "read_median_ms": round(median(samples), 2), "read_max_ms": round(max(samples), 2),
                                      "read_and_republish_elapsed_s": round(elapsed, 3)}, ensure_ascii=False))
                    assert client.get(target + "/records", params={"query": "발행 parser"}).raise_for_status().json()[0]["id"] == work
                    assert client.get(target + "/records", params={"query": "발행 parser"}).raise_for_status().json()[0]["developer_appearance"] == 2
                    if os.environ.get("SPECTHREAD_TEAM_BROWSER_CHECK"):
                        subprocess.run([os.environ["SPECTHREAD_TEAM_NODE"], os.environ["SPECTHREAD_TEAM_BROWSER_CHECK"], url], check=True)
                    transport = "local HTTP" if local_http else "HTTPS"
                    print(f"PASS: Core completion -> Sync {transport} -> Team search, no-op, backup, restoration and republish")
            finally:
                server.should_exit = True
                thread.join(timeout=10)


if __name__ == "__main__":
    import faulthandler
    # Fail with all thread stacks rather than leaving a stuck platform CI alive.
    faulthandler.dump_traceback_later(90, exit=True)
    try:
        main()
    finally:
        faulthandler.cancel_dump_traceback_later()
