"""Local Team server commands."""
import argparse
import os
from getpass import getpass
from pathlib import Path
import sys

from alembic.script.revision import RevisionError
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
import uvicorn

from .api import create_app, create_user, validate_password
from .operations import copy_database
from .publications import create_storage, write_transaction
from .schema import ensure_schema, prepare_local_database, upgrade_database


def prompt_secret(prompt):
    if sys.stdin.isatty():
        return getpass(prompt)
    print(prompt, end='', file=sys.stderr, flush=True)
    value = sys.stdin.readline()
    if not value:
        raise EOFError('Secret input closed')
    return value.rstrip('\r\n')


def main(argv=None):
    os.environ.update(PYTHONUTF8="1",PYTHONIOENCODING="utf-8")
    for stream in (sys.stdin,sys.stdout,sys.stderr):
        if hasattr(stream,"reconfigure"):stream.reconfigure(encoding="utf-8",errors="replace")
    parser = argparse.ArgumentParser(prog="specthread-team")
    parser.add_argument("--database", required=True, type=Path)
    commands = parser.add_subparsers(dest="command", required=True)
    pm = commands.add_parser("create-pm")
    pm.add_argument("username")
    commands.add_parser("prepare-local")
    serve = commands.add_parser("serve")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8443)
    serve.add_argument("--cert")
    serve.add_argument("--key")
    serve.add_argument("--http", action="store_true", help="Use HTTP on 127.0.0.1 only")
    for command in ("backup", "restore", "update"):
        copy = commands.add_parser(command)
        copy.add_argument("path", type=Path)
    args = parser.parse_args(argv)
    if args.command == "prepare-local":
        try:
            backup = prepare_local_database(args.database)
        except (OSError, ValueError, RuntimeError, RevisionError, SQLAlchemyError) as error:
            print(f"Team DB 자동 업데이트에 실패했습니다. 기존 데이터는 보존했습니다. ({error})", file=sys.stderr)
            return 1
        if backup is not None:
            print(f"Team DB를 업데이트했습니다. 이전 DB 백업 {backup}", flush=True)
        return 0
    if args.command == "update":
        try:
            copy_database(args.database, args.path)
            candidate = create_storage(args.path)
            try:
                upgrade_database(candidate)
            finally:
                candidate.dispose()
        except (OSError, ValueError) as error:
            parser.error(str(error))
        return 0
    if args.command in {"backup", "restore"}:
        source, destination = (args.database, args.path) if args.command == "backup" else (args.path, args.database)
        try:
            copy_database(source, destination)
        except (OSError, ValueError) as error:
            parser.error(str(error))
        return 0
    if args.command == "serve":
        if args.http and (args.host != "127.0.0.1" or args.cert or args.key):
            serve.error("--http requires 127.0.0.1 and does not accept TLS options")
        if not args.http and not (args.cert and args.key):
            serve.error("HTTPS requires --cert and --key")
        uvicorn.run(create_app(args.database, local_http=args.http), host=args.host, port=args.port,
                    ssl_certfile=args.cert, ssl_keyfile=args.key, access_log=False, proxy_headers=not args.http)
        return 0
    try:
        while True:
            password = prompt_secret("PM 비밀번호 (4~512자): ")
            try:
                validate_password(password)
            except ValueError as error:
                print(f"{error} 다시 입력해 주세요.", file=sys.stderr)
                continue
            if prompt_secret("PM 비밀번호 확인: ") == password:
                break
            print("비밀번호 확인이 일치하지 않습니다. 처음부터 다시 입력해 주세요.", file=sys.stderr)
    except (EOFError, KeyboardInterrupt):
        print("\nPM 계정 설정을 취소했습니다.", file=sys.stderr)
        return 130
    engine = create_storage(args.database)
    try:
        ensure_schema(engine)
        with write_transaction(engine) as connection:
            identifier = create_user(connection, args.username, password, pm=True)
    except IntegrityError:
        parser.error("A PM or the named user already exists")
    except ValueError as error:
        parser.error(str(error))
    finally:
        engine.dispose()
    print(identifier)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
