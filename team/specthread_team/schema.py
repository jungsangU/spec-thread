"""Alembic schema entry points for Team databases."""
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory

from .operations import copy_database
from .publications import create_storage, write_transaction


def migration_config():
    config = Config()
    config.set_main_option("script_location", str(Path(__file__).with_name("migrations")).replace("%", "%%"))
    return config


def _upgrade(connection, config):
    config.attributes["connection"] = connection
    command.upgrade(config, "head")


def ensure_schema(engine):
    config = migration_config()
    head = ScriptDirectory.from_config(config).get_current_head()
    with write_transaction(engine) as connection:
        current = MigrationContext.configure(connection).get_current_revision()
        if current is None:
            _upgrade(connection, config)
        elif current != head:
            raise RuntimeError("Team database requires an explicit update")


def upgrade_database(engine):
    with write_transaction(engine) as connection:
        _upgrade(connection, migration_config())


def prepare_local_database(database: Path):
    """Back up and migrate an existing local database during local installation."""
    if not database.is_file():
        return None
    config = migration_config()
    scripts = ScriptDirectory.from_config(config)
    head = scripts.get_current_head()
    engine = create_storage(database)
    try:
        with write_transaction(engine) as connection:
            current = MigrationContext.configure(connection).get_current_revision()
            if current == head:
                return None
            # Resolve the forward path before backing up or touching an unknown schema.
            if current is None:
                raise ValueError("기존 Team DB의 버전을 확인할 수 없습니다.")
            tuple(scripts.iterate_revisions(head, current))
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            backup = database.with_name(f"{database.stem}.before-update-{timestamp}-{uuid4().hex[:8]}.sqlite")
            # The write transaction excludes concurrent writes while SQLite copies
            # the committed source via its separate read connection.
            copy_database(database, backup)
            _upgrade(connection, config)
            if connection.exec_driver_sql("PRAGMA quick_check").fetchall() != [("ok",)]:
                raise ValueError("업데이트한 Team DB의 무결성 검사에 실패했습니다.")
        return backup
    finally:
        engine.dispose()
