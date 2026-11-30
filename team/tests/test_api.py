from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from uuid import uuid4

from fastapi.testclient import TestClient

from specthread_team.api import _install_accounts, create_app, create_user
from specthread_team.publications import create_storage, initialize_storage, write_transaction
from specthread_sync.cli import _opener, _package_payload, build_package


class ApiTest(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        database = Path(directory.name) / "test.sqlite"
        engine = create_storage(database)
        self.addCleanup(engine.dispose)
        initialize_storage(engine)
        _install_accounts(engine)
        with write_transaction(engine) as connection:
            self.pm = create_user(connection, "pm", "pm-test-password", pm=True)
        app = create_app(database)
        self.admin = self.enterContext(TestClient(app, base_url="https://team.test"))
        self.member = self.enterContext(TestClient(app, base_url="https://team.test"))
        self.publisher = self.enterContext(TestClient(app, base_url="https://team.test"))
        self.assertEqual(self.admin.post("/api/session", json={"username": "pm", "password": "pm-test-password"}).status_code, 200)
        member = self.admin.post("/api/users", json={"username": "developer", "password": "developer-test-password"})
        self.assertEqual(member.status_code, 201, member.text)
        self.developer = member.json()["id"]
        self.assertEqual(self.member.post("/api/session", json={
            "username": "developer", "password": "developer-test-password",
        }).status_code, 200)

    def project(self):
        identifier = str(uuid4())
        url = f"/api/projects/{identifier}"
        self.assertEqual(self.admin.put(url).status_code, 201)
        return identifier, url

    def token(self, project, publisher):
        result = self.admin.put(f"{project}/publisher/{publisher}")
        self.assertEqual(result.status_code, 200, result.text)
        return {"Authorization": "Bearer " + result.json()["token"]}

    def test_publisher_isolation_rotation_search_and_restoration(self):
        project, url = self.project()
        _, unrelated = self.project()
        self.assertEqual(self.admin.put(f"{url}/members/{self.developer}").status_code, 201)
        headers = self.token(url, self.developer)
        self.assertEqual(self.publisher.get(unrelated + "/publication-state", headers=headers).status_code, 403)
        self.assertEqual(self.member.get(unrelated + "/records?query=parser").status_code, 404)
        identifier = str(uuid4())
        work = str(uuid4())
        snapshot = {"project_id": project, "records": [
            {"kind": "project", "id": project, "content": {"project_id": project}},
            {"kind": "feature", "id": identifier, "content": {
                "id": identifier, "name": "정식설계 parser", "status": "active", "dependencies": [],
            }},
            {"kind": "work_item", "id": work, "content": {
                "id": work, "status": "completed", "declared_features": [identifier], "actual_features": [identifier],
                "validation": {"status": "passed", "gates": []},
            }},
        ]}
        state = self.publisher.get(url + "/publication-state", headers=headers).json()
        package = build_package(snapshot, state, None)
        first = self.publisher.post(url + "/publications", headers=headers, json=package)
        self.assertEqual(first.status_code, 201, first.text)
        retry = self.publisher.post(url + "/publications", headers=headers, json=package)
        self.assertEqual(first.json(), retry.json())
        records = self.member.get(url + "/records", params={"query": "설계 parser"}).json()
        self.assertEqual([row["id"] for row in records], [identifier])
        unchanged = self.publisher.get(url + "/publication-state", headers=headers).json()
        self.assertEqual(build_package(snapshot, unchanged, None)["changes"], [])
        collaboration = url + "/collaboration/work_item/" + work
        note = {"body": "PM private note", "kind": "note"}
        self.assertEqual(self.admin.post(collaboration + "/comments", json=note).status_code, 201)
        self.assertEqual(self.member.post(collaboration + "/comments", json=note).status_code, 403)
        self.assertEqual(self.member.get(url + "/collaboration/search", params={"query": "private"}).json(), [])
        self.assertEqual(len(self.admin.get(url + "/collaboration/search", params={"query": "private"}).json()), 1)
        comment = self.admin.post(collaboration + "/comments", json={"body": "Result verified", "mentions": [self.developer]})
        self.assertEqual(comment.status_code, 201, comment.text)
        reply = self.member.post(collaboration + "/comments", json={"body": "Acknowledged", "parent": comment.json()["id"]})
        self.assertEqual(reply.status_code, 201, reply.text)
        self.assertEqual(len(self.member.get("/api/notifications").json()), 1)
        entry = url + "/collaboration/comments/" + reply.json()["id"]
        self.assertEqual(self.member.patch(entry, json={"body": "Edited reply"}).status_code, 200)
        self.assertEqual(self.admin.delete(entry).status_code, 404)
        self.assertEqual(self.member.put(collaboration + "/bookmark?active=true").status_code, 200)
        self.assertTrue(self.member.get(collaboration).json()["bookmarked"])
        self.assertFalse(self.admin.get(collaboration).json()["acknowledged"])
        self.assertEqual(self.admin.post(url + "/collaboration/acknowledgements", json={"items": [work]}).status_code, 200)

        request = {"head": None, "revision": first.json()["revision"]}
        self.assertEqual(self.member.post(url + "/restorations", json=request).status_code, 403)
        self.assertEqual(self.admin.post(url + "/restorations", json=request).status_code, 200)
        self.assertEqual(self.member.get(url + "/records", params={"query": "설계 parser"}).json(), [])
        member_entries = self.member.get(collaboration).json()
        self.assertTrue(member_entries["withdrawn"])
        self.assertEqual([entry["body"] for entry in member_entries["entries"]], ["Result verified", "Edited reply"])
        admin_entries = self.admin.get(collaboration).json()
        self.assertIn("PM private note", [entry["body"] for entry in admin_entries["entries"]])
        replacement = self.token(url, self.pm)
        self.assertEqual(self.publisher.get(url + "/publication-state", headers=headers).status_code, 403)
        state = self.publisher.get(url + "/publication-state", headers=replacement).json()
        self.assertEqual(state["records"], [])
        republish = self.publisher.post(url + "/publications", headers=replacement,
                                        json=build_package(snapshot, state, None))
        self.assertEqual(republish.status_code, 201, republish.text)
        self.assertEqual(self.admin.put(url + "/lifecycle", json={"state": "disconnected"}).status_code, 200)
        self.assertEqual(self.publisher.get(url + "/publication-state", headers=replacement).status_code, 403)
        self.assertTrue(self.admin.get(url + "/records").json())
        self.assertEqual(self.admin.put(url + "/lifecycle", json={"state": "connected"}).status_code, 200)
        self.assertTrue(self.admin.get(url + "/records").json())
        self.assertEqual(self.admin.request("DELETE", url, json={"project_id": project}).status_code, 409)
        self.assertEqual(self.admin.put(url + "/lifecycle", json={"state": "archived"}).status_code, 200)
        self.assertEqual(self.admin.request("DELETE", url, json={"project_id": project}).status_code, 200)
        self.assertEqual(self.member.get(url + "/records").status_code, 404)

    def test_pm_nickname_follows_linked_profiles_without_changing_publications(self):
        projects = [self.project(), self.project()]
        profiles = [str(uuid4()) for _ in range(3)]
        def publish_developers(project, url, people):
            self.admin.put(f"{url}/members/{self.developer}").raise_for_status()
            headers = self.token(url, self.pm)
            records = [{"kind": "project", "id": project, "content": {"project_id": project}}]
            for profile, name in people:
                work = str(uuid4())
                records.append({"kind": "work_item", "id": work, "content": {
                    "id": work, "status": "completed", "declared_features": [], "actual_features": [],
                    "developer": {"id": profile, "name": name}, "validation": {"status": "passed", "gates": []},
                }})
            snapshot = {"project_id": project, "records": records}
            state = self.publisher.get(url + "/publication-state", headers=headers).raise_for_status().json()
            self.publisher.post(url + "/publications", headers=headers,
                                json=build_package(snapshot, state, None)).raise_for_status()
            return headers

        project, url = projects[0]
        headers = publish_developers(project, url, [(profiles[0], "원본 이름"), (profiles[1], "별개 개발자")])
        other_project, other_url = projects[1]
        publish_developers(other_project, other_url, [(profiles[2], "다른 이름")])
        before = self.publisher.get(url + "/publication-state", headers=headers).json()
        path = f"{url}/developers/{profiles[0]}/nickname"
        nickname = {"nickname": "  팀 이름  "}
        self.assertEqual(self.member.put(path, json=nickname).status_code, 403)
        self.assertEqual(self.admin.put(path, json=nickname).raise_for_status().json(), {"nickname": "팀 이름"})
        self.admin.put(f"{url}/developers/{profiles[1]}/nickname", json=nickname).raise_for_status()
        self.admin.put(f"{url}/developers/{profiles[0]}/{self.developer}").raise_for_status()
        self.admin.put(f"{other_url}/developers/{profiles[2]}/{self.developer}").raise_for_status()
        def people(url):
            return {row["content"]["developer"]["name"]: (row["developer_account"], row["developer_nickname"])
                    for row in self.member.get(url + "/records").raise_for_status().json() if row["kind"] == "work_item"}
        self.assertEqual(people(url), {"원본 이름": (self.developer, "팀 이름"), "별개 개발자": (None, "팀 이름")})
        self.assertEqual(people(other_url), {"다른 이름": (self.developer, "팀 이름")})
        self.admin.put(path, json={"nickname": ""}).raise_for_status()
        self.assertEqual(people(other_url), {"다른 이름": (self.developer, None)})
        self.assertEqual(people(url)["별개 개발자"], (None, "팀 이름"))
        self.assertEqual(self.publisher.get(url + "/publication-state", headers=headers).json(), before)


class SyncPayloadTest(unittest.TestCase):
    def test_http_requires_explicit_loopback_opt_in(self):
        with self.assertRaisesRegex(ValueError, "HTTPS"):
            _opener("http://127.0.0.1:8443", None)
        with self.assertRaisesRegex(ValueError, "Local HTTP"):
            _opener("http://example.com:8443", None, local_http=True)
        self.assertIsNotNone(_opener("http://127.0.0.1:8443", None, local_http=True))

    def test_probable_credential_blocked_without_echo(self):
        marker = "-----BEGIN PRIVATE KEY-----"
        with self.assertRaisesRegex(ValueError, "probable credential") as error:
            _package_payload({"message": marker})
        self.assertNotIn(marker, str(error.exception))

class PartialPublicationTest(unittest.TestCase):
    def test_partial_snapshot_does_not_delete_omitted_or_update_immutable_rows(self):
        from hashlib import sha256
        project,feature,work,missing=(str(uuid4()) for _ in range(4))
        rows=[{'kind':'feature','id':feature,'content':{'name':'new draft'}},{'kind':'work_item','id':work,'content':{'untrusted':'changes'}}]
        server={'head':None,'revision':0,'records':[{'kind':kind,'id':id,'hash':sha256(b'old').hexdigest()} for kind,id in [('feature',feature),('work_item',work),('decision',missing)]]}
        snapshot={'project_id':project,'records':rows,'partial':True,'only_if_new':[{'kind':'feature','id':feature}]}
        self.assertEqual(build_package(snapshot,server,None)['changes'],[])

    def test_team_module_entry_point_works_without_inline_code(self):
        import subprocess,sys
        result=subprocess.run([sys.executable,'-X','utf8','-m','specthread_team.cli','--help'],capture_output=True,encoding='utf-8',timeout=10)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('--database',result.stdout)

    def test_piped_secrets_do_not_open_windows_console_or_echo_values(self):
        import io
        from contextlib import redirect_stderr
        from unittest.mock import patch
        from specthread_sync import cli as sync_cli
        from specthread_team import cli as team_cli
        for module in (sync_cli,team_cli):
            with patch.object(module.sys,'stdin',io.StringIO(' 비밀 값 \r\n')), patch.object(module,'getpass',side_effect=AssertionError('must not read console')), redirect_stderr(io.StringIO()) as error:
                self.assertEqual(module.prompt_secret('Password: '),' 비밀 값 ')
                self.assertNotIn('비밀',error.getvalue())
            with patch.object(module.sys,'stdin',io.StringIO('')), redirect_stderr(io.StringIO()):
                with self.assertRaises(EOFError):module.prompt_secret('Password: ')
            terminal=io.StringIO();terminal.isatty=lambda:True
            with patch.object(module.sys,'stdin',terminal), patch.object(module,'getpass',return_value='hidden') as getpass:
                self.assertEqual(module.prompt_secret('Password: '),'hidden');getpass.assert_called_once()
