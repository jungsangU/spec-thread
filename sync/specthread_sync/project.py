"""Connect and publish from a local SpecThread app project."""
import argparse
from getpass import getpass
from http.cookiejar import CookieJar
import json
import os
from pathlib import Path
import subprocess
import sys
from urllib.error import HTTPError
from urllib.request import HTTPCookieProcessor, Request
from uuid import UUID, uuid4

from .cli import _opener, _save_pending, main as publish


def connect(team, ca, project_id, label):
    opener = _opener(team, ca, local_http=team.startswith("http://"))
    opener.add_handler(HTTPCookieProcessor(CookieJar()))

    def send(path, payload):
        request = Request(team + path, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
        with opener.open(request, timeout=20) as response:
            return json.load(response)

    username = input("Team PM 아이디 [pm]: ").strip() or "pm"
    try:
        send("/api/session", {"username": username, "password": getpass("Team PM 비밀번호: ")})
        return send(f"/api/projects/{project_id}/connect-local", {"label": label[:120]})["token"]
    except HTTPError as error:
        messages = {
            401: "Team PM 아이디와 비밀번호를 확인하세요.",
            403: "프로젝트 연결에는 Team PM 계정이 필요합니다.",
            404: "Team 서버를 최신 버전으로 설치하고 다시 시작하세요.",
            409: "프로젝트에 이미 Publisher가 있거나 보관 상태입니다. Team Settings에서 기존 연결을 확인하세요.",
        }
        raise ValueError(messages.get(error.code, f"Team 연결 요청이 실패했습니다 (HTTP {error.code}).")) from error


def main(argv=None, *, root=None):
    os.environ.update(PYTHONUTF8='1',PYTHONIOENCODING='utf-8')
    for stream in (sys.stdin,sys.stdout,sys.stderr):
        if hasattr(stream,'reconfigure'):stream.reconfigure(encoding='utf-8',errors='replace')
    parser = argparse.ArgumentParser(prog="specthread")
    commands = parser.add_subparsers(dest="action", required=True)
    setup = commands.add_parser("connect")
    setup.add_argument("--team", default="http://127.0.0.1:8443")
    setup.add_argument("--ca", type=Path)
    commands.add_parser("publish").add_argument("-m", "--message")
    commands.add_parser("profile").add_argument("--name")
    args = parser.parse_args(argv)
    try:
        root = (root or Path.cwd()).resolve(strict=True)
        runner = root / ".specify/sdd-core"

        def core(*values):
            return subprocess.run([sys.executable, "-X", "utf8", str(runner), "--root", str(root), *values],
                                  check=True, capture_output=True, text=True, encoding="utf-8", env={**os.environ,"PYTHONUTF8":"1","PYTHONIOENCODING":"utf-8"}).stdout.strip()

        if args.action in {"profile", "connect"}:
            profile = json.loads(core("developer-profile-status"))
            if args.action == "profile" and profile and args.name is None:
                print(f"{profile['name']} · {profile['id']}")
                return 0
            if profile is None or args.action == "profile":
                supplied = args.name if args.action == "profile" else None
                identifier = profile["id"] if profile else str(uuid4())
                while True:
                    name = supplied if supplied is not None else input("담당자 이름 또는 닉네임을 입력하세요: ")
                    try:
                        saved = json.loads(core("developer-profile", identifier, name))
                    except subprocess.CalledProcessError as error:
                        if supplied is not None or not sys.stdin.isatty() or '담당자 이름' not in error.stderr:
                            raise
                        print(error.stderr.strip(), file=sys.stderr)
                    else:
                        print(f"{saved['name']} · {saved['id']}")
                        break
            if args.action == "profile":
                return 0
        project_id = str(UUID(core("project-id")))
        cache = Path(os.environ.get("SPEC_THREAD_CACHE", Path.home() / ".cache/spec-thread")).expanduser()
        storage = (cache / "team-connections").resolve()
        if storage.is_relative_to(root):
            raise ValueError("Team 인증 정보는 앱 밖에 저장해야 합니다. SPEC_THREAD_CACHE 경로를 확인하세요.")
        config_file = storage / f"{project_id}.json"
        if args.action == "connect":
            if config_file.exists():
                raise ValueError("이미 연결되어 있습니다. python specthread publish 로 발행하세요.")
            storage.mkdir(parents=True, exist_ok=True, mode=0o700)
            team = args.team.rstrip("/")
            ca = str(args.ca.resolve(strict=True)) if args.ca else None
            token = connect(team, ca, project_id, root.name)
            _save_pending(config_file, {"team": team, "ca": ca, "token": token})
            print("Team 연결 완료. python specthread publish 로 발행하세요.")
            return 0
        if not config_file.is_file():
            raise ValueError("먼저 python specthread connect 로 Team에 연결하세요.")
        config = json.loads(config_file.read_bytes())
        options = ["--project", str(root), "--project-id", project_id, "--team", config["team"],
                   "--pending", str(storage / f"{project_id}.pending.json")]
        if config["team"].startswith("http://"):
            options.append("--local-http")
        if config["ca"]:
            options.extend(["--ca", config["ca"]])
        if args.message:
            options.extend(["-m", args.message])
        return publish(options, token=config["token"])
    except subprocess.CalledProcessError as error:
        print(error.stderr.strip() or "앱 프로젝트의 SpecThread Core를 확인하세요.", file=sys.stderr)
    except (OSError, ValueError) as error:
        print(f"SpecThread: {error}", file=sys.stderr)
    except (EOFError, KeyboardInterrupt):
        print("\nTeam 연결을 취소했습니다.", file=sys.stderr)
        return 130
    return 1


if __name__ == "__main__":
    sys.exit(main())
