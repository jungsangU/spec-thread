"""Alembic schema entry points for fresh databases and explicit updates."""
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory

from .publications import write_transaction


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
