"""Consistent backups and restore-to-new-file operations for the Team database."""
from contextlib import closing
import os
from pathlib import Path
import sqlite3
from tempfile import NamedTemporaryFile


def copy_database(source: Path, destination: Path):
    source = source.resolve(strict=True)
    destination = destination.absolute()
    if destination.exists() or destination.is_symlink():
        raise FileExistsError("Destination already exists")
    with NamedTemporaryFile(dir=destination.parent, prefix=".team-backup-", delete=False) as temporary:
        staged = Path(temporary.name)
    try:
        with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as original:
            with closing(sqlite3.connect(staged)) as copy:
                original.backup(copy)
                if copy.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
                    raise ValueError("SQLite backup integrity check failed")
                if copy.execute("SELECT name FROM sqlite_master WHERE name='project_state'").fetchone() is None:
                    raise ValueError("The source is not a Team database")
                copy.execute("PRAGMA journal_mode=DELETE")
        # Windows FlushFileBuffers needs a writable descriptor.
        with staged.open("r+b") as stream:
            os.fsync(stream.fileno())
        os.link(staged, destination)
    finally:
        staged.unlink(missing_ok=True)
