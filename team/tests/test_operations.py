from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from uuid import uuid4

from alembic import command
from alembic.runtime.migration import MigrationContext

from specthread_team.operations import copy_database
from specthread_team.publications import create_storage, register_project, write_transaction
from specthread_team.schema import ensure_schema, migration_config, prepare_local_database, upgrade_database


class MigrationTest(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(TemporaryDirectory())
        self.path = Path(directory)
        self.original = self.path / "team.sqlite"
        self.engine = create_storage(self.original)
        self.addCleanup(self.engine.dispose)
        self.project = str(uuid4())
        with write_transaction(self.engine) as connection:
            config = migration_config()
            config.attributes["connection"] = connection
            command.upgrade(config, "0001_initial")
            register_project(connection, self.project)

    def revision(self, engine):
        with engine.connect() as connection:
            return MigrationContext.configure(connection).get_current_revision()

    def test_update_migrates_backup_without_touching_original(self):
        with self.assertRaisesRegex(RuntimeError, "explicit update"):
            ensure_schema(self.engine)
        destination = self.path / "upgraded.sqlite"
        copy_database(self.original, destination)
        upgraded = create_storage(destination)
        self.addCleanup(upgraded.dispose)
        upgrade_database(upgraded)
        self.assertEqual(self.revision(self.engine), "0001_initial")
        self.assertEqual(self.revision(upgraded), "0003_developer_nicknames")
        with upgraded.connect() as connection:
            status = connection.exec_driver_sql("SELECT lifecycle FROM project_state WHERE project_id=?", (self.project,)).scalar_one()
            self.assertEqual(status, "connected")

    def test_local_install_creates_one_backup_and_preserves_project(self):
        backup = prepare_local_database(self.original)
        self.assertIsNotNone(backup)
        self.assertEqual(self.revision(self.engine), "0003_developer_nicknames")
        with self.engine.connect() as connection:
            self.assertEqual(connection.exec_driver_sql("SELECT project_id FROM project_state").scalar_one(), self.project)
        archived = create_storage(backup)
        self.addCleanup(archived.dispose)
        self.assertEqual(self.revision(archived), "0001_initial")
        self.assertIsNone(prepare_local_database(self.original))
        self.assertEqual(list(self.path.glob("*.before-update-*.sqlite")), [backup])

    def test_failed_local_upgrade_rolls_back_and_retains_backup(self):
        def fail(connection, _config):
            connection.exec_driver_sql("CREATE TABLE incomplete_migration (data TEXT)")
            raise RuntimeError("injected migration failure")

        with patch("specthread_team.schema._upgrade", side_effect=fail):
            with self.assertRaisesRegex(RuntimeError, "injected"):
                prepare_local_database(self.original)
        self.assertEqual(self.revision(self.engine), "0001_initial")
        self.assertEqual(len(list(self.path.glob("*.before-update-*.sqlite"))), 1)
        with self.engine.connect() as connection:
            self.assertIsNone(connection.exec_driver_sql(
                "SELECT name FROM sqlite_master WHERE name='incomplete_migration'"
            ).scalar_one_or_none())

    def test_failed_update_leaves_the_backup_schema_intact(self):
        candidate = self.path / "candidate.sqlite"
        copy_database(self.original, candidate)
        engine = create_storage(candidate)
        self.addCleanup(engine.dispose)

        def fail(connection, _config):
            connection.exec_driver_sql("CREATE TABLE incomplete_migration (data TEXT)")
            raise RuntimeError("injected migration failure")

        with patch("specthread_team.schema._upgrade", side_effect=fail):
            with self.assertRaisesRegex(RuntimeError, "injected"):
                upgrade_database(engine)
        self.assertEqual(self.revision(self.engine), "0001_initial")
        self.assertEqual(self.revision(engine), "0001_initial")
        with engine.connect() as connection:
            self.assertIsNone(connection.exec_driver_sql(
                "SELECT name FROM sqlite_master WHERE name='incomplete_migration'",
            ).scalar_one_or_none())
