"""Build and submit a project-bound publication over HTTPS."""
import argparse
from getpass import getpass
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import ssl
import subprocess
import sys
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPSHandler, HTTPRedirectHandler, ProxyHandler, Request, build_opener
from uuid import UUID, uuid4


def prompt_secret(prompt):
    # Windows getpass reads the console even when stdin is a redirected pipe.
    # Read an explicitly supplied pipe without echoing its contents or waiting
    # for a second, unrelated console; interactive terminals retain no-echo input.
    if sys.stdin.isatty():
        return getpass(prompt)
    print(prompt, end='', file=sys.stderr, flush=True)
    value = sys.stdin.readline()
    if not value:
        raise EOFError('Secret input closed')
    return value.rstrip('\r\n')


class RejectRedirect(HTTPRedirectHandler):
    def redirect_request(self, *_args, **_kwargs):
        return None


_SECRET = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(?:gh[pousr]_|github_pat_|sk-)[A-Za-z0-9_-]{24,}"
    r"|\bAKIA[A-Z0-9]{16}\b|authorization\s*:\s*bearer\s+[A-Za-z0-9._~+/=-]{12,}",
    re.IGNORECASE,
)


def _json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def build_package(snapshot, server, message):
    known = {(record["kind"], record["id"]): record["hash"] for record in server["records"]}
    changes = []
    only_new={(r['kind'],r['id']) for r in snapshot.get('only_if_new',[])}
    for record in snapshot["records"]:
        key = (record["kind"], record["id"])
        if key in known and (key in only_new or record['kind']=='work_item'):
            known.pop(key);continue
        content_hash = sha256(_json(record["content"])).hexdigest()
        if known.pop(key, None) != content_hash:
            changes.append(dict(record, hash=content_hash))
    for kind, identifier in sorted(known):
        if kind != "work_item" and not snapshot.get("partial",False):
            changes.append({"kind": kind, "id": identifier, "content": None, "hash": None})
    return {"schema": 1, "id": str(uuid4()), "head": server["head"], "revision": server["revision"],
            "message": message, "changes": changes}


def _opener(server, ca, *, local_http=False):
    parsed = urlsplit(server)
    if local_http:
        if (parsed.scheme != "http" or parsed.hostname != "127.0.0.1" or parsed.username is not None
                or parsed.query or parsed.fragment or ca):
            raise ValueError("Local HTTP requires an http://127.0.0.1 Team URL and no CA option")
        return build_opener(ProxyHandler({}), RejectRedirect())
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username is not None
            or parsed.password is not None or parsed.query or parsed.fragment):
        raise ValueError("Provide the configured HTTPS Team URL")
    return build_opener(HTTPSHandler(context=ssl.create_default_context(cafile=ca)), RejectRedirect())


def _package_payload(package):
    payload = _json(package)
    if _SECRET.search(payload.decode("utf-8")):
        raise ValueError("Publication contains a probable credential or private key")
    return payload


def _request(opener, url, token, package=None):
    payload = None if package is None else _package_payload(package)
    request = Request(url, data=payload,
                      headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    with opener.open(request, timeout=30) as response:
        return json.load(response)


def _save_pending(path, payload):
    with NamedTemporaryFile(dir=path.parent, prefix=".publication-", delete=False) as stream:
        staged = Path(stream.name)
        try:
            stream.write(_json(payload))
            stream.flush()
            os.fsync(stream.fileno())
            stream.close()
            os.link(staged, path)
        finally:
            staged.unlink(missing_ok=True)


def main(argv=None, *, token=None):
    os.environ.update(PYTHONUTF8='1',PYTHONIOENCODING='utf-8')
    for stream in (sys.stdin,sys.stdout,sys.stderr):
        if hasattr(stream,'reconfigure'):stream.reconfigure(encoding='utf-8',errors='replace')
    parser = argparse.ArgumentParser(prog="specthread-sync")
    parser.add_argument("--project", type=Path, default=Path.cwd())
    parser.add_argument("--team", required=True, help="Configured HTTPS Team URL")
    parser.add_argument("--project-id", required=True, type=UUID)
    parser.add_argument("--ca", help="CA bundle for the configured Team server")
    parser.add_argument("--local-http", action="store_true", help="Allow HTTP to 127.0.0.1 only")
    parser.add_argument("--token-file", type=Path)
    parser.add_argument("-m", "--message")
    parser.add_argument("--pending", required=True, type=Path,
                        help="Local file outside the project used to resume interrupted submissions")
    args = parser.parse_args(argv)
    try:
        root = args.project.resolve(strict=True)
        pending = args.pending.resolve()
        if pending.is_relative_to(root):
            raise ValueError("The pending package must be outside the project")
        opener = _opener(args.team, args.ca, local_http=args.local_http)
        team = args.team.rstrip("/")
        url = f"{team}/api/projects/{args.project_id}"
        if args.token_file and args.token_file.resolve().is_relative_to(root):
            raise ValueError("The token file must be outside the project")
        if token is None:
            token = args.token_file.read_text(encoding="utf-8").strip() if args.token_file else prompt_secret("Publisher token: ")
        if not token:
            raise ValueError("Publisher token is empty")
        if pending.exists():
            saved = json.loads(pending.read_bytes())
            if saved["target"] != url:
                raise ValueError("Pending package belongs to a different Team project")
            package = saved["package"]
        else:
            runner = root / ".specify" / "sdd-core"
            result = subprocess.run([sys.executable, "-X", "utf8", str(runner), "--root", str(root), "team-snapshot"],
                                    check=True, capture_output=True, text=True, encoding="utf-8", env={**os.environ,"PYTHONUTF8":"1","PYTHONIOENCODING":"utf-8"})
            snapshot = json.loads(result.stdout)
            if snapshot["project_id"] != str(args.project_id):
                raise ValueError("Local project UUID does not match Team project")
            server = _request(opener, url + "/publication-state", token)
            package = build_package(snapshot, server, args.message)
            if not package["changes"]:
                print("No changes to publish")
                return 0
            _package_payload(package)
            _save_pending(pending, {"target": url, "package": package})
        receipt = _request(opener, url + "/publications", token, package)
        pending.unlink(missing_ok=True)
        print(json.dumps(receipt, ensure_ascii=False))
        return 0
    except (EOFError, KeyboardInterrupt):
        print("Publication cancelled", file=sys.stderr)
        return 130
    except HTTPError as error:
        print(f"Team request failed (HTTP {error.code})", file=sys.stderr)
    except subprocess.CalledProcessError as error:
        detail=(error.stderr or "").strip()[:2000]
        print("Core 발행 자료를 읽지 못했습니다" + (": " + detail if detail else ""), file=sys.stderr)
    except (ValueError, OSError, URLError) as error:
        print(f"Publication failed: {error}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
