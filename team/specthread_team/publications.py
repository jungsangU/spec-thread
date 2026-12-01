"""Transaction primitives for official records and their publication history."""
from datetime import datetime, timezone
import hashlib
import json
from contextlib import contextmanager
from uuid import UUID

from sqlalchemy import create_engine, event, URL


SCHEMA = 1
KINDS = {"project", "feature", "work_item", "decision", "special_logic"}
CONTEXT_FIELDS = {"background", "objective", "requirements", "constraints", "direction", "decisions",
                  "changes", "special_logic_changes", "outcome", "unresolved"}


class PublicationConflict(ValueError):
    """The requested change conflicts with the stored project history."""


def canonical_json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def create_storage(path):
    engine = create_engine(URL.create("sqlite", database=str(path)))

    @event.listens_for(engine, "connect")
    def configure(connection, _):
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = WAL")

    return engine


def initialize_storage(engine):
    with write_transaction(engine) as connection:
        install_publications(connection)


def install_publications(connection):
    statements = (
        """CREATE TABLE IF NOT EXISTS project_state (
            project_id TEXT PRIMARY KEY, head TEXT, revision INTEGER NOT NULL DEFAULT 0
        )""",
        """CREATE TABLE IF NOT EXISTS publications (
            project_id TEXT NOT NULL REFERENCES project_state(project_id),
            id TEXT NOT NULL, parent TEXT, publisher_id TEXT NOT NULL, published_at TEXT NOT NULL,
            request_hash TEXT NOT NULL, message TEXT, revision INTEGER NOT NULL,
            PRIMARY KEY (project_id, id)
        )""",
        """CREATE TABLE IF NOT EXISTS official_records (
            record_number INTEGER PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project_state(project_id),
            kind TEXT NOT NULL, record_id TEXT NOT NULL, content TEXT NOT NULL, content_hash TEXT NOT NULL,
            UNIQUE (project_id, kind, record_id)
        )""",
        """CREATE TABLE IF NOT EXISTS publication_changes (
            project_id TEXT NOT NULL, publication_id TEXT NOT NULL, kind TEXT NOT NULL,
            record_id TEXT NOT NULL, previous_content TEXT, next_content TEXT,
            PRIMARY KEY (project_id, publication_id, kind, record_id),
            FOREIGN KEY (project_id, publication_id) REFERENCES publications(project_id, id)
        )""",
        """CREATE TABLE IF NOT EXISTS restoration_audit (
            project_id TEXT NOT NULL REFERENCES project_state(project_id), revision INTEGER NOT NULL,
            actor_id TEXT NOT NULL, restored_at TEXT NOT NULL, previous_head TEXT NOT NULL, restored_head TEXT,
            PRIMARY KEY (project_id, revision)
        )""",
        """CREATE TABLE IF NOT EXISTS work_item_identity (
            project_id TEXT NOT NULL REFERENCES project_state(project_id), record_id TEXT NOT NULL,
            content_hash TEXT NOT NULL, PRIMARY KEY (project_id, record_id)
        )""",
        """CREATE VIRTUAL TABLE IF NOT EXISTS official_search USING fts5(
            content, tokenize='trigram'
        )""",
    )
    for statement in statements:
        connection.exec_driver_sql(statement)


@contextmanager
def write_transaction(engine):
    with engine.connect() as connection:
        connection.exec_driver_sql("BEGIN IMMEDIATE")
        yield connection
        connection.commit()


def _uuid(value):
    if not isinstance(value, str) or str(UUID(value)) != value:
        raise ValueError("Expected a canonical UUID")
    return value


def register_project(connection, project_id):
    connection.exec_driver_sql(
        "INSERT INTO project_state(project_id) VALUES (?)",
        (_uuid(project_id),),
    )


def project_state(connection, project_id):
    row = connection.exec_driver_sql(
        "SELECT head, revision FROM project_state WHERE project_id = ?", (project_id,),
    ).mappings().one_or_none()
    if row is None:
        raise KeyError(project_id)
    return dict(row)


def _validate_fields(value, required, optional=()):
    if not isinstance(value, dict) or not required <= value.keys() or value.keys() - required - set(optional):
        raise ValueError("Unsupported official record fields")


def _text(value, limit=32000):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError("Invalid official text field")


def _validate_record(project, kind, identifier, content):
    if kind == "project":
        _validate_fields(content, {"project_id"})
        if project != identifier or content["project_id"] != project:
            raise ValueError("Project identity mismatch")
        return
    if content.get("id") != identifier:
        raise ValueError("Record identity mismatch")
    if kind in {"decision", "special_logic"}:
        fields = {"id", "key", "text"}
        if kind == "special_logic":
            fields.add("feature_id")
        _validate_fields(content, fields)
        if kind == "special_logic":
            _uuid(content["feature_id"])
        _text(content["key"], 200)
        _text(content["text"])
        return
    if kind == "feature":
        _validate_fields(content, {"id", "name", "status", "dependencies"}, {"requirements"})
        _text(content["name"], 1000)
        _text(content["status"], 40)
        if not isinstance(content["dependencies"], list):
            raise ValueError("Expected feature dependency list")
        for dependency in content["dependencies"]:
            _validate_fields(dependency, {"feature_id", "type"})
            _uuid(dependency["feature_id"])
            _text(dependency["type"], 40)
        if not isinstance(content.get("requirements", []), list):
            raise ValueError("Expected feature requirements list")
        for requirement in content.get("requirements", []):
            _validate_fields(requirement, {"id", "text"})
            _text(requirement["id"], 200)
            _text(requirement["text"])
        return
    _validate_fields(content, {"id", "status", "declared_features", "actual_features", "validation"},
                     {"started_at", "completed_at", "developer", "request_context", "development_context"})
    if content["status"] != "completed":
        raise ValueError("Only completed Work Items can be published")
    for name in ("declared_features", "actual_features"):
        if not isinstance(content[name], list):
            raise ValueError("Expected feature UUID list")
        for feature in content[name]:
            _uuid(feature)
    for name in ("started_at", "completed_at"):
        if name in content:
            _text(content[name], 40)
            if datetime.fromisoformat(content[name]).utcoffset() is None:
                raise ValueError("Work Item timestamps require an explicit UTC offset")
    if "developer" in content:
        _validate_fields(content["developer"], {"id", "name"})
        _uuid(content["developer"]["id"])
        _text(content["developer"]["name"], 1000)
    if "development_context" in content:
        _validate_fields(content["development_context"], set(), CONTEXT_FIELDS)
        for value in content["development_context"].values():
            _text(value)
    if "request_context" in content:
        _validate_fields(content["request_context"], set(), {"background", "objective", "requirements", "constraints"})
        for value in content["request_context"].values():
            _text(value)
    result = content["validation"]
    _validate_fields(result, {"status", "gates"})
    if result["status"] != "passed" or not isinstance(result["gates"], list):
        raise ValueError("Official validation result required")
    for gate in result["gates"]:
        _validate_fields(gate, {"id", "status"})
        _text(gate["id"], 200)
        _text(gate["status"], 40)


def _validate_change(project, change):
    if change.keys() != {"kind", "id", "content", "hash"}:
        raise ValueError("Invalid change fields")
    kind, identifier = change["kind"], change["id"]
    if not isinstance(kind, str) or kind not in KINDS:
        raise ValueError("Invalid record identity")
    _uuid(identifier)
    content = change["content"]
    if content is not None and not isinstance(content, dict):
        raise ValueError("Official records must be JSON objects")
    expected = None if content is None else digest(content)
    if change["hash"] != expected:
        raise ValueError("Content hash mismatch")
    if content is not None:
        _validate_record(project, kind, identifier, content)
    elif kind not in {"feature", "decision", "special_logic"}:
        raise ValueError("This record cannot be deleted by publication")
    return kind, identifier


def _write_record(connection, project_id, kind, record_id, content):
    key = (project_id, kind, record_id)
    current = connection.exec_driver_sql(
        "SELECT record_number, content FROM official_records WHERE project_id=? AND kind=? AND record_id=?",
        key,
    ).one_or_none()
    if current is not None:
        connection.exec_driver_sql("DELETE FROM official_search WHERE rowid=?", (current.record_number,))
    if content is None:
        connection.exec_driver_sql(
            "DELETE FROM official_records WHERE project_id=? AND kind=? AND record_id=?", key,
        )
    else:
        content_hash = digest(json.loads(content))
        record_number = connection.exec_driver_sql(
            """INSERT INTO official_records(project_id, kind, record_id, content, content_hash)
               VALUES (?, ?, ?, ?, ?)
               ON CONFLICT(project_id, kind, record_id)
               DO UPDATE SET content=excluded.content, content_hash=excluded.content_hash
               RETURNING record_number""",
            (*key, content, content_hash),
        ).scalar_one()
        connection.exec_driver_sql(
            "INSERT INTO official_search(rowid, content) VALUES (?, ?)", (record_number, content),
        )
    return None if current is None else current.content


def _now():
    return datetime.now(timezone.utc).isoformat()


def publish(connection, project_id, publisher_id, package):
    """Apply a package inside the caller's write transaction, after authorization."""
    if package.keys() != {"schema", "id", "head", "revision", "message", "changes"}:
        raise ValueError("Invalid publication fields")
    if type(package["schema"]) is not int or package["schema"] != SCHEMA:
        raise ValueError("Unsupported publication schema")
    publication_id = _uuid(package["id"])
    message = package["message"]
    if message is not None and (not isinstance(message, str) or len(message) > 2000):
        raise ValueError("Invalid publication message")
    request_hash = digest(package)
    state = project_state(connection, project_id)
    prior = connection.exec_driver_sql(
        "SELECT request_hash, publisher_id, revision FROM publications WHERE project_id=? AND id=?",
        (project_id, publication_id),
    ).one_or_none()
    if prior is not None:
        if prior.request_hash != request_hash or prior.publisher_id != publisher_id:
            raise PublicationConflict("Publication ID already used")
        return {"id": publication_id, "revision": prior.revision}
    if type(package["revision"]) is not int or package["revision"] != state["revision"] or package["head"] != state["head"]:
        raise PublicationConflict("Publication base changed")
    changes = package["changes"]
    if not isinstance(changes, list) or not changes or len(changes) > 10000:
        raise ValueError("A publication requires between 1 and 10000 changes")
    keys = [_validate_change(project_id, change) for change in changes]
    if len(set(keys)) != len(keys):
        raise ValueError("Duplicate change")
    if state["head"] is None and ("project", project_id) not in keys:
        raise ValueError("Initial publication requires project identity")
    revision = state["revision"] + 1
    connection.exec_driver_sql(
        """INSERT INTO publications(project_id, id, parent, publisher_id, published_at, request_hash, message, revision)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (project_id, publication_id, state["head"], publisher_id, _now(), request_hash, message, revision),
    )
    for change, (kind, record_id) in zip(changes, keys, strict=True):
        content = change["content"]
        encoded = None if content is None else canonical_json(content)
        if kind == "work_item":
            connection.exec_driver_sql(
                "INSERT OR IGNORE INTO work_item_identity VALUES (?, ?, ?)",
                (project_id, record_id, change["hash"]),
            )
            stored = connection.exec_driver_sql(
                "SELECT content_hash FROM work_item_identity WHERE project_id=? AND record_id=?",
                (project_id, record_id),
            ).scalar_one()
            if stored != change["hash"]:
                raise PublicationConflict("Completed Work Item content changed")
        previous = _write_record(connection, project_id, kind, record_id, encoded)
        if previous == encoded:
            raise ValueError("Publication contains a no-op change")
        connection.exec_driver_sql(
            "INSERT INTO publication_changes VALUES (?, ?, ?, ?, ?, ?)",
            (project_id, publication_id, kind, record_id, previous, encoded),
        )
    connection.exec_driver_sql(
        "UPDATE project_state SET head=?, revision=? WHERE project_id=?",
        (publication_id, revision, project_id),
    )
    return {"id": publication_id, "revision": revision}


def restore(connection, project_id, actor_id, target, expected_revision):
    """Restore an ancestor or the initial empty state in one write transaction."""
    state = project_state(connection, project_id)
    if state["revision"] != expected_revision:
        raise PublicationConflict("Publication base changed")
    head = state["head"]
    if target == head:
        return state
    current = head
    while current != target:
        if current is None:
            raise PublicationConflict("Restore target is not an ancestor of the current publication")
        changes = connection.exec_driver_sql(
            """SELECT kind, record_id, previous_content FROM publication_changes
               WHERE project_id=? AND publication_id=?""",
            (project_id, current),
        )
        for change in changes:
            _write_record(connection, project_id, change.kind, change.record_id, change.previous_content)
        current = connection.exec_driver_sql(
            "SELECT parent FROM publications WHERE project_id=? AND id=?", (project_id, current),
        ).scalar_one()
    revision = state["revision"] + 1
    connection.exec_driver_sql(
        "INSERT INTO restoration_audit VALUES (?, ?, ?, ?, ?, ?)",
        (project_id, revision, actor_id, _now(), head, target),
    )
    connection.exec_driver_sql(
        "UPDATE project_state SET head=?, revision=? WHERE project_id=?", (target, revision, project_id),
    )
    return {"head": target, "revision": revision}
