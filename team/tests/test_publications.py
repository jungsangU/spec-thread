import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

from specthread_team.publications import (
    PublicationConflict, create_storage, digest, initialize_storage, project_state,
    publish, register_project, restore, write_transaction,
)


class PublicationTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.engine = create_storage(Path(directory.name) / "team.sqlite")
        self.addCleanup(self.engine.dispose)
        initialize_storage(self.engine)
        self.project = str(uuid4())
        self.feature = str(uuid4())
        self.work = str(uuid4())
        with write_transaction(self.engine) as connection:
            register_project(connection, self.project)

    def package(self, head, revision, *changes):
        if head is None:
            content = {"project_id": self.project}
            changes = ({"kind": "project", "id": self.project, "content": content, "hash": digest(content)}, *changes)
        return {"schema": 1, "id": str(uuid4()), "head": head, "revision": revision,
                "message": None, "changes": list(changes)}

    def change(self, kind, text):
        if kind == "feature":
            identifier = self.feature
            content = {"id": identifier, "name": text, "status": "active", "dependencies": []}
        else:
            identifier = self.work
            content = {"id": identifier, "status": "completed", "declared_features": [],
                       "actual_features": [], "validation": {"status": "passed", "gates": []},
                       "development_context": {"outcome": text}}
        return {"kind": kind, "id": identifier, "content": content, "hash": digest(content)}

    def send(self, package):
        with write_transaction(self.engine) as connection:
            return publish(connection, self.project, "publisher", package)

    def query(self, query):
        with self.engine.connect() as connection:
            return connection.exec_driver_sql(
                """SELECT record_id FROM official_search
                   JOIN official_records ON record_number=official_search.rowid
                   WHERE project_id=? AND official_search MATCH ?""", (self.project, query),
            ).scalars().all()

    def test_retry_conflict_restore_and_republish(self):
        old = self.change("feature", "초기설계 parser")
        first = self.package(None, 0, old)
        receipt = self.send(first)
        self.assertEqual(self.send(first), receipt)
        item = self.change("work_item", "재시도 기록")
        updated = self.change("feature", "변경설계 parser")
        second = self.package(first["id"], 1, updated, item)
        self.send(second)
        self.assertEqual(self.query('"변경설계" AND "parser"'), [self.feature])
        self.assertEqual(self.query('"재시도"'), [self.work])

        with write_transaction(self.engine) as connection:
            state = restore(connection, self.project, "pm", first["id"], 2)
        self.assertEqual(state, {"head": first["id"], "revision": 3})
        self.assertEqual(self.query('"초기설계"'), [self.feature])
        self.assertEqual(self.query('"재시도"'), [])
        with self.assertRaises(PublicationConflict):
            self.send(self.package(first["id"], 1, updated))
        self.send(self.package(first["id"], 3, updated, item))
        self.assertEqual(self.query('"재시도"'), [self.work])

    def test_write_failure_rolls_back_records_search_and_head(self):
        item = self.change("work_item", "공식기록")
        first = self.package(None, 0, item)
        self.send(first)
        feature = self.change("feature", "임시기록")
        revised_item = self.change("work_item", "수정기록")
        second = self.package(first["id"], 1, feature, revised_item)
        with self.assertRaises(PublicationConflict):
            self.send(second)
        self.assertEqual(self.query('"임시기록"'), [])
        self.assertEqual(self.query('"공식기록"'), [self.work])
        with self.engine.connect() as connection:
            self.assertEqual(project_state(connection, self.project), {"head": first["id"], "revision": 1})
            count = connection.exec_driver_sql("SELECT count(*) FROM publications").scalar_one()
            self.assertEqual(count, 1)

    def test_hash_mismatch_rejected(self):
        change = self.change("feature", "정상기록")
        change["content"]["name"] = "변조기록"
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            self.send(self.package(None, 0, change))

    def test_unsupported_schema_or_missing_project_record_rejected(self):
        package = self.package(None, 0, self.change("feature", "공식설계"))
        with self.assertRaisesRegex(ValueError, "Unsupported publication schema"):
            self.send(dict(package, schema=2))
        with self.assertRaisesRegex(ValueError, "requires project identity"):
            self.send(dict(package, changes=package["changes"][1:]))

    def test_concurrent_same_base_has_one_winner(self):
        requests = [self.package(None, 0, self.change("feature", text)) for text in ("첫 번째", "두 번째")]

        def attempt(package):
            try:
                return self.send(package)
            except PublicationConflict:
                return None

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(attempt, requests))
        self.assertEqual(sum(result is not None for result in results), 1)


if __name__ == "__main__":
    unittest.main()
