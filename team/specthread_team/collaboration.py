"""Central collaboration records kept independently of official publications."""
from datetime import datetime, timezone
from typing import Literal
from uuid import UUID, uuid4

from fastapi import HTTPException
from pydantic import BaseModel, Field


class CommentInput(BaseModel):
    body: str = Field(min_length=1, max_length=12000)
    kind: Literal["comment", "note"] = "comment"
    parent: UUID | None = None
    mentions: list[UUID] = Field(default_factory=list, max_length=20)


class TextInput(BaseModel):
    body: str = Field(min_length=1, max_length=12000)


class Acknowledgements(BaseModel):
    items: list[UUID] = Field(min_length=1, max_length=100)


def install(connection):
    statements = (
        """CREATE TABLE IF NOT EXISTS collaboration (
           id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project_state(project_id),
           target_kind TEXT NOT NULL, target_id TEXT NOT NULL, author_id TEXT NOT NULL REFERENCES users(id),
           kind TEXT NOT NULL, body TEXT NOT NULL, parent TEXT REFERENCES collaboration(id),
           created_at TEXT NOT NULL, edited_at TEXT, deleted_at TEXT)""",
        """CREATE INDEX IF NOT EXISTS collaboration_target
           ON collaboration(project_id, target_kind, target_id, created_at)""",
        """CREATE TABLE IF NOT EXISTS bookmarks (
           user_id TEXT NOT NULL REFERENCES users(id), project_id TEXT NOT NULL REFERENCES project_state(project_id),
           target_kind TEXT NOT NULL, target_id TEXT NOT NULL, PRIMARY KEY(user_id, project_id, target_kind, target_id))""",
        """CREATE TABLE IF NOT EXISTS acknowledgements (
           project_id TEXT NOT NULL REFERENCES project_state(project_id),
           target_id TEXT NOT NULL, recorded_at TEXT NOT NULL, PRIMARY KEY(project_id, target_id))""",
        """CREATE TABLE IF NOT EXISTS notifications (
           user_id TEXT NOT NULL REFERENCES users(id), comment_id TEXT NOT NULL REFERENCES collaboration(id),
           read_at TEXT, PRIMARY KEY(user_id, comment_id))""",
    )
    for sql in statements:
        connection.exec_driver_sql(sql)


def _now():
    return datetime.now(timezone.utc).isoformat()


def _target(connection, project, kind, identifier):
    if kind not in {"project", "feature", "work_item", "publication", "special_logic"}:
        raise HTTPException(404, "Target not found")
    if kind == "publication":
        row = connection.exec_driver_sql(
            "SELECT 1 FROM publications WHERE project_id=? AND id=?", (project, identifier),
        ).scalar_one_or_none()
        if row is None:
            raise HTTPException(404, "Target not found")
        return not bool(connection.exec_driver_sql(
            """WITH RECURSIVE live(id) AS (
               SELECT head FROM project_state WHERE project_id=? UNION ALL
               SELECT p.parent FROM publications p JOIN live ON p.id=live.id WHERE p.project_id=?
               ) SELECT 1 FROM live WHERE id=?""", (project, project, identifier),
        ).scalar_one_or_none())
    key = (project, kind, identifier)
    if connection.exec_driver_sql(
        "SELECT 1 FROM official_records WHERE project_id=? AND kind=? AND record_id=?", key,
    ).scalar_one_or_none():
        return False
    if connection.exec_driver_sql(
        "SELECT 1 FROM publication_changes WHERE project_id=? AND kind=? AND record_id=? LIMIT 1", key,
    ).scalar_one_or_none():
        return True
    raise HTTPException(404, "Target not found")


def mount(app, engine, require_access, session_user):
    from fastapi import Cookie
    from typing import Annotated
    from .publications import write_transaction

    Session = Annotated[str | None, Cookie(alias="team_session")]
    prefix = "/api/projects/{project_id}/collaboration"

    @app.get(prefix + "/participants")
    def participants(project_id: UUID, session: Session = None):
        project = str(project_id)
        with engine.connect() as connection:
            connection.exec_driver_sql("BEGIN")
            user = require_access(connection, project, session)
            rows = connection.exec_driver_sql(
                """SELECT u.id, u.username FROM users u WHERE u.id<>? AND
                   (u.is_pm=1 OR EXISTS (SELECT 1 FROM memberships m WHERE m.project_id=? AND m.user_id=u.id))
                   ORDER BY u.username""", (user.id, project),
            ).mappings().all()
        return [dict(row) for row in rows]

    @app.get(prefix + "/search")
    def search_collaboration(project_id: UUID, query: str, session: Session = None):
        project = str(project_id)
        if not query.strip() or len(query) > 200:
            raise HTTPException(422, "Invalid search request")
        with engine.connect() as connection:
            connection.exec_driver_sql("BEGIN")
            user = require_access(connection, project, session)
            terms = query.split()
            matching = " AND ".join("instr(lower(body), lower(?))>0" for _ in terms)
            rows = connection.exec_driver_sql(
                """SELECT id, body, target_kind, target_id FROM collaboration WHERE project_id=?
                   AND deleted_at IS NULL AND (kind='comment' OR ?) AND """ + matching +
                " ORDER BY created_at DESC LIMIT 100", (project, user.is_pm, *terms),
            ).mappings().all()
        return [{"kind": "collaboration", "id": row["id"], "content": dict(row)} for row in rows]

    @app.get(prefix + "/{kind}/{target_id}")
    def view(project_id: UUID, kind: str, target_id: UUID, session: Session = None):
        project, identifier = str(project_id), str(target_id)
        with engine.connect() as connection:
            connection.exec_driver_sql("BEGIN")
            user = require_access(connection, project, session)
            withdrawn = _target(connection, project, kind, identifier)
            rows = connection.exec_driver_sql(
                """SELECT c.id, c.kind, c.author_id, u.username, c.body, c.parent, c.created_at,
                   c.edited_at, c.deleted_at FROM collaboration c JOIN users u ON u.id=c.author_id
                   WHERE c.project_id=? AND c.target_kind=? AND c.target_id=?
                   AND (c.kind='comment' OR ?) ORDER BY c.created_at, c.id""",
                (project, kind, identifier, user.is_pm),
            ).mappings().all()
            bookmarked = connection.exec_driver_sql(
                "SELECT 1 FROM bookmarks WHERE user_id=? AND project_id=? AND target_kind=? AND target_id=?",
                (user.id, project, kind, identifier),
            ).scalar_one_or_none()
            acknowledged = kind == "work_item" and connection.exec_driver_sql(
                "SELECT 1 FROM acknowledgements WHERE project_id=? AND target_id=?", (project, identifier),
            ).scalar_one_or_none()
        return {"withdrawn": withdrawn, "bookmarked": bool(bookmarked), "acknowledged": bool(acknowledged),
                "entries": [dict(row) for row in rows], "can_acknowledge": bool(user.is_pm), "actor": user.id}

    @app.post(prefix + "/{kind}/{target_id}/comments", status_code=201)
    def comment(project_id: UUID, kind: str, target_id: UUID, request: CommentInput, session: Session = None):
        project, target = str(project_id), str(target_id)
        identifier = str(uuid4())
        body = request.body.strip()
        parent = str(request.parent) if request.parent else None
        if not body or (request.kind == "note" and (parent or request.mentions)):
            raise HTTPException(422, "Invalid collaboration entry")
        with write_transaction(engine) as connection:
            user = require_access(connection, project, session)
            _target(connection, project, kind, target)
            if request.kind == "note" and not user.is_pm:
                raise HTTPException(403, "PM access required")
            if parent and connection.exec_driver_sql(
                """SELECT 1 FROM collaboration WHERE id=? AND project_id=? AND target_kind=?
                   AND target_id=? AND kind='comment' AND deleted_at IS NULL""",
                (parent, project, kind, target),
            ).scalar_one_or_none() is None:
                raise HTTPException(404, "Reply target not found")
            connection.exec_driver_sql(
                """INSERT INTO collaboration(id, project_id, target_kind, target_id, author_id,
                   kind, body, parent, created_at) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (identifier, project, kind, target, user.id, request.kind, body, parent, _now()),
            )
            for person in set(map(str, request.mentions)) - {user.id}:
                allowed = connection.exec_driver_sql(
                    """SELECT 1 FROM users WHERE id=? AND
                       (is_pm=1 OR EXISTS (SELECT 1 FROM memberships WHERE project_id=? AND user_id=?))""",
                    (person, project, person),
                ).scalar_one_or_none()
                if allowed is None:
                    raise HTTPException(422, "Mentioned user cannot access this project")
                connection.exec_driver_sql("INSERT INTO notifications VALUES(?, ?, NULL)", (person, identifier))
        return {"id": identifier}

    @app.patch(prefix + "/comments/{entry_id}")
    def edit(project_id: UUID, entry_id: UUID, request: TextInput, session: Session = None):
        body = request.body.strip()
        if not body:
            raise HTTPException(422, "Comment body required")
        change_entry(project_id, entry_id, session, body)
        return {"updated": True}

    @app.delete(prefix + "/comments/{entry_id}")
    def delete(project_id: UUID, entry_id: UUID, session: Session = None):
        change_entry(project_id, entry_id, session, None)
        return {"deleted": True}

    def change_entry(project_id, entry_id, session, body):
        project, entry = str(project_id), str(entry_id)
        with write_transaction(engine) as connection:
            user = require_access(connection, project, session)
            row = connection.exec_driver_sql(
                "SELECT author_id, kind FROM collaboration WHERE project_id=? AND id=? AND deleted_at IS NULL",
                (project, entry),
            ).one_or_none()
            if row is None or row.author_id != user.id or (row.kind == "note" and not user.is_pm):
                raise HTTPException(404, "Entry not found")
            if body is None:
                connection.exec_driver_sql("UPDATE collaboration SET body='', deleted_at=? WHERE id=?", (_now(), entry))
                connection.exec_driver_sql("DELETE FROM notifications WHERE comment_id=?", (entry,))
            else:
                connection.exec_driver_sql("UPDATE collaboration SET body=?, edited_at=? WHERE id=?", (body, _now(), entry))

    @app.put(prefix + "/{kind}/{target_id}/bookmark")
    def bookmark(project_id: UUID, kind: str, target_id: UUID, active: bool, session: Session = None):
        project, identifier = str(project_id), str(target_id)
        with write_transaction(engine) as connection:
            user = require_access(connection, project, session)
            _target(connection, project, kind, identifier)
            key = (user.id, project, kind, identifier)
            if active:
                connection.exec_driver_sql("INSERT OR IGNORE INTO bookmarks VALUES(?, ?, ?, ?)", key)
            else:
                connection.exec_driver_sql(
                    "DELETE FROM bookmarks WHERE user_id=? AND project_id=? AND target_kind=? AND target_id=?", key,
                )
        return {"bookmarked": active}

    @app.post(prefix + "/acknowledgements")
    def acknowledge(project_id: UUID, request: Acknowledgements, session: Session = None):
        project = str(project_id)
        with write_transaction(engine) as connection:
            user = require_access(connection, project, session)
            if not user.is_pm:
                raise HTTPException(403, "PM access required")
            for identifier in set(map(str, request.items)):
                if _target(connection, project, "work_item", identifier):
                    raise HTTPException(409, "Work Item has been withdrawn")
                connection.exec_driver_sql(
                    "INSERT OR IGNORE INTO acknowledgements VALUES(?, ?, ?)", (project, identifier, _now()),
                )
        return {"acknowledged": True}

    @app.get("/api/notifications")
    def notifications(session: Session = None):
        with engine.connect() as connection:
            connection.exec_driver_sql("BEGIN")
            user = session_user(connection, session)
            rows = connection.exec_driver_sql(
                """SELECT n.comment_id, n.read_at, c.project_id, c.target_kind, c.target_id, c.created_at
                   FROM notifications n JOIN collaboration c ON c.id=n.comment_id
                   WHERE n.user_id=? AND (? OR EXISTS (
                   SELECT 1 FROM memberships m WHERE m.project_id=c.project_id AND m.user_id=?))
                   ORDER BY c.created_at DESC LIMIT 100""", (user.id, user.is_pm, user.id),
            ).mappings().all()
        return [dict(row) for row in rows]

    @app.put("/api/notifications/{comment_id}")
    def notification_read(comment_id: UUID, session: Session = None):
        with write_transaction(engine) as connection:
            user = session_user(connection, session)
            count = connection.exec_driver_sql(
                "UPDATE notifications SET read_at=? WHERE user_id=? AND comment_id=?",
                (_now(), user.id, str(comment_id)),
            ).rowcount
            if not count:
                raise HTTPException(404, "Notification not found")
        return {"read": True}
