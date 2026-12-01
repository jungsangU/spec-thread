"""Team API for authenticated publication and PM restoration."""
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import secrets
from typing import Annotated, Any, Literal
from uuid import UUID, uuid4

from fastapi import Cookie, FastAPI, Header, HTTPException, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from . import collaboration
from .publications import (
    PublicationConflict, create_storage, initialize_storage, project_state,
    publish, register_project, restore, write_transaction,
)


def _secret_hash(secret):
    return hashlib.sha256(secret.encode()).hexdigest()


def _password_hash(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1).hex()


def _install_accounts(engine):
    with write_transaction(engine) as connection:
        install_accounts(connection)


def install_accounts(connection):
    statements = (
        """CREATE TABLE IF NOT EXISTS users (
           id TEXT PRIMARY KEY, username TEXT UNIQUE NOT NULL, salt TEXT NOT NULL,
           password_hash TEXT NOT NULL, is_pm INTEGER NOT NULL DEFAULT 0)""",
        "CREATE UNIQUE INDEX IF NOT EXISTS single_pm ON users(is_pm) WHERE is_pm=1",
        """CREATE TABLE IF NOT EXISTS sessions (
           token_hash TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id),
           expires_at TEXT NOT NULL)""",
        """CREATE TABLE IF NOT EXISTS memberships (
           project_id TEXT NOT NULL REFERENCES project_state(project_id),
           user_id TEXT NOT NULL REFERENCES users(id), PRIMARY KEY(project_id,user_id))""",
        """CREATE TABLE IF NOT EXISTS publishers (
           project_id TEXT PRIMARY KEY REFERENCES project_state(project_id),
           user_id TEXT NOT NULL REFERENCES users(id), token_hash TEXT UNIQUE NOT NULL)""",
        """CREATE TABLE IF NOT EXISTS project_labels (
           project_id TEXT PRIMARY KEY REFERENCES project_state(project_id), label TEXT NOT NULL)""",
        """CREATE TABLE IF NOT EXISTS registration_requests (
           project_id TEXT PRIMARY KEY, label TEXT NOT NULL, user_id TEXT NOT NULL REFERENCES users(id),
           approved_at TEXT)""",
        """CREATE TABLE IF NOT EXISTS developer_links (
           project_id TEXT NOT NULL REFERENCES project_state(project_id), profile_id TEXT NOT NULL,
           user_id TEXT NOT NULL REFERENCES users(id), PRIMARY KEY(project_id, profile_id))""",
    )
    for statement in statements:
        connection.exec_driver_sql(statement)
    collaboration.install(connection)


def validate_password(password):
    if len(password) < 4:
        raise ValueError("비밀번호는 4자 이상이어야 합니다.")
    if len(password) > 512:
        raise ValueError("비밀번호는 512자 이하여야 합니다.")


def create_user(connection, username, password, *, pm=False):
    if not username or len(username) > 100:
        raise ValueError("아이디는 1~100자여야 합니다.")
    validate_password(password)
    salt = secrets.token_bytes(16)
    identifier = str(uuid4())
    connection.exec_driver_sql(
        "INSERT INTO users VALUES (?, ?, ?, ?, ?)",
        (identifier, username, salt.hex(), _password_hash(password, salt), int(pm)),
    )
    return identifier


def _session_user(connection, session, *, pm=False):
    if not session:
        raise HTTPException(401, "Sign-in required")
    user = connection.exec_driver_sql(
        """SELECT users.id, users.is_pm FROM sessions JOIN users ON users.id=sessions.user_id
           WHERE token_hash=? AND expires_at>?""",
        (_secret_hash(session), datetime.now(timezone.utc).isoformat()),
    ).one_or_none()
    if user is None:
        raise HTTPException(401, "Sign-in required")
    if pm and not user.is_pm:
        raise HTTPException(403, "PM access required")
    return user


def _publisher(connection, project, authorization):
    scheme, _, token = (authorization or "").partition(" ")
    if scheme.lower() != "bearer" or len(token) > 128 or not token:
        raise HTTPException(401, "Publisher token required")
    identifier = connection.exec_driver_sql(
        """SELECT p.user_id FROM publishers p JOIN project_state s ON s.project_id=p.project_id
           WHERE p.project_id=? AND p.token_hash=? AND s.lifecycle='connected'""",
        (project, _secret_hash(token)),
    ).scalar_one_or_none()
    if identifier is None:
        raise HTTPException(403, "Publisher access denied")
    return identifier


def _require_access(connection, project, session):
    user = _session_user(connection, session)
    if not user.is_pm and connection.exec_driver_sql(
        "SELECT 1 FROM memberships WHERE project_id=? AND user_id=?", (project, user.id),
    ).scalar_one_or_none() is None:
        raise HTTPException(404, "Project not found")
    try:
        project_state(connection, project)
    except KeyError as error:
        raise HTTPException(404, "Project not found") from error
    return user


def _delete_archived_project(connection, project):
    state = connection.exec_driver_sql("SELECT lifecycle FROM project_state WHERE project_id=?", (project,)).scalar_one()
    if state != "archived":
        raise HTTPException(409, "Archive the project before permanent deletion")
    connection.exec_driver_sql(
        "DELETE FROM notifications WHERE comment_id IN (SELECT id FROM collaboration WHERE project_id=?)", (project,),
    )
    connection.exec_driver_sql(
        "DELETE FROM official_search WHERE rowid IN (SELECT record_number FROM official_records WHERE project_id=?)", (project,),
    )
    connection.exec_driver_sql("DELETE FROM developer_nicknames WHERE identity LIKE ?", (project + ":%",))
    for table in ("bookmarks", "collaboration", "acknowledgements", "developer_links", "registration_requests",
                  "publishers", "memberships", "project_labels", "restoration_audit", "publication_changes",
                  "work_item_identity", "official_records", "publications", "project_state"):
        connection.exec_driver_sql(f"DELETE FROM {table} WHERE project_id=?", (project,))


class Credentials(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=512)


class Package(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    schema_version: int = Field(alias="schema")
    id: str
    head: str | None
    revision: int
    message: str | None = Field(max_length=2000)
    changes: list[dict[str, Any]] = Field(min_length=1, max_length=10000)


class Restoration(BaseModel):
    head: UUID | None
    revision: int = Field(ge=0)


class ProjectLabel(BaseModel):
    label: str = Field(min_length=1, max_length=120)


class ProjectLifecycle(BaseModel):
    state: Literal["connected", "disconnected", "archived"]


class DeletionConfirmation(BaseModel):
    project_id: UUID


class DeveloperNickname(BaseModel):
    nickname: str = Field(max_length=80)


class Appearance(BaseModel):
    appearance: int = Field(ge=0, le=7)


Session = Annotated[str | None, Cookie(alias="team_session")]
Authorization = Annotated[str | None, Header()]


def create_app(database, *, local_http=False):
    engine = create_storage(database)

    @asynccontextmanager
    async def lifespan(_app):
        from .schema import ensure_schema

        ensure_schema(engine)
        yield
        engine.dispose()

    app = FastAPI(title="SpecThread Team", lifespan=lifespan)
    if local_http:
        from starlette.middleware.trustedhost import TrustedHostMiddleware

        app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_request, _error):
        return JSONResponse({"detail": "Invalid request fields"}, status_code=422)

    @app.post("/api/session")
    def sign_in(credentials: Credentials, response: Response):
        with write_transaction(engine) as connection:
            row = connection.exec_driver_sql(
                "SELECT id, salt, password_hash FROM users WHERE username=?",
                (credentials.username,),
            ).one_or_none()
            candidate = _password_hash(credentials.password, bytes.fromhex(row.salt) if row else bytes(16))
            if row is None or not secrets.compare_digest(candidate, row.password_hash):
                raise HTTPException(401, "Invalid credentials")
            token = secrets.token_urlsafe(32)
            expires = datetime.now(timezone.utc) + timedelta(hours=12)
            connection.exec_driver_sql("DELETE FROM sessions WHERE expires_at<=?", (datetime.now(timezone.utc).isoformat(),))
            connection.exec_driver_sql(
                "INSERT INTO sessions VALUES (?, ?, ?)", (_secret_hash(token), row.id, expires.isoformat()),
            )
        response.set_cookie("team_session", token, expires=expires, secure=not local_http, httponly=True, samesite="strict")
        return {"id": row.id}

    @app.delete("/api/session")
    def sign_out(response: Response, session: Session = None):
        if session:
            with write_transaction(engine) as connection:
                connection.exec_driver_sql("DELETE FROM sessions WHERE token_hash=?", (_secret_hash(session),))
        response.delete_cookie("team_session", secure=not local_http, httponly=True, samesite="strict")
        return {"signed_out": True}

    @app.get("/api/session")
    def current_session(session: Session = None):
        with engine.connect() as connection:
            user = _session_user(connection, session)
            appearance = connection.exec_driver_sql(
                "SELECT appearance FROM avatar_preferences WHERE user_id=?", (user.id,),
            ).scalar_one_or_none()
        return {"id": user.id, "is_pm": bool(user.is_pm), "appearance": appearance}

    @app.put("/api/session/appearance")
    def set_appearance(data: Appearance, session: Session = None):
        with write_transaction(engine) as connection:
            user = _session_user(connection, session)
            connection.exec_driver_sql(
                """INSERT INTO avatar_preferences VALUES (?, ?) ON CONFLICT(user_id)
                   DO UPDATE SET appearance=excluded.appearance""", (user.id, data.appearance),
            )
        return {"appearance": data.appearance}

    @app.post("/api/users", status_code=201)
    def add_user(credentials: Credentials, session: Session = None):
        from sqlalchemy.exc import IntegrityError

        try:
            with write_transaction(engine) as connection:
                _session_user(connection, session, pm=True)
                identifier = create_user(connection, credentials.username, credentials.password)
        except ValueError as error:
            raise HTTPException(422, str(error)) from error
        except IntegrityError as error:
            raise HTTPException(409, "Username already exists") from error
        return {"id": identifier}

    @app.get("/api/users")
    def users(session: Session = None):
        with engine.connect() as connection:
            _session_user(connection, session, pm=True)
            rows = connection.exec_driver_sql("SELECT id, username, is_pm FROM users ORDER BY username").mappings().all()
        return [dict(row) for row in rows]

    @app.put("/api/projects/{project_id}", status_code=201)
    def add_project(project_id: UUID, data: ProjectLabel | None = None, session: Session = None):
        from sqlalchemy.exc import IntegrityError

        try:
            with write_transaction(engine) as connection:
                _session_user(connection, session, pm=True)
                register_project(connection, str(project_id))
                if data and data.label.strip():
                    connection.exec_driver_sql("INSERT INTO project_labels VALUES(?, ?)", (str(project_id), data.label.strip()))
        except IntegrityError as error:
            raise HTTPException(409, "Project already registered") from error
        return {"id": project_id}

    @app.get("/api/projects")
    def projects(session: Session = None):
        with engine.connect() as connection:
            connection.exec_driver_sql("BEGIN")
            caller = _session_user(connection, session)
            rows = connection.exec_driver_sql(
                """SELECT s.project_id, s.head, s.lifecycle, p.published_at, l.label FROM project_state s
                   LEFT JOIN publications p ON p.project_id=s.project_id AND p.id=s.head
                   LEFT JOIN project_labels l ON l.project_id=s.project_id
                   WHERE ? OR EXISTS (SELECT 1 FROM memberships m WHERE m.project_id=s.project_id AND m.user_id=?)
                   ORDER BY p.published_at DESC, s.project_id""", (caller.is_pm, caller.id),
            ).mappings().all()
        return [dict(row) for row in rows]

    @app.post("/api/projects/{project_id}/connect-local")
    def connect_local(project_id: UUID, data: ProjectLabel, session: Session = None):
        project = str(project_id)
        with write_transaction(engine) as connection:
            caller = _session_user(connection, session, pm=True)
            lifecycle = connection.exec_driver_sql(
                "SELECT lifecycle FROM project_state WHERE project_id=?", (project,),
            ).scalar_one_or_none()
            if lifecycle is None:
                register_project(connection, project)
                connection.exec_driver_sql("INSERT INTO project_labels VALUES(?, ?)", (project, data.label.strip()))
            elif lifecycle != "connected":
                raise HTTPException(409, "Project is disconnected or archived")
            if connection.exec_driver_sql("SELECT 1 FROM publishers WHERE project_id=?", (project,)).scalar_one_or_none():
                raise HTTPException(409, "Project already has a Publisher")
            token = secrets.token_urlsafe(32)
            connection.exec_driver_sql("INSERT INTO publishers VALUES (?, ?, ?)",
                                       (project, caller.id, _secret_hash(token)))
        return {"token": token}

    @app.put("/api/projects/{project_id}/lifecycle")
    def update_lifecycle(project_id: UUID, data: ProjectLifecycle, session: Session = None):
        project = str(project_id)
        with write_transaction(engine) as connection:
            _session_user(connection, session, pm=True)
            _require_access(connection, project, session)
            connection.exec_driver_sql("UPDATE project_state SET lifecycle=? WHERE project_id=?", (data.state, project))
            if data.state != "connected":
                connection.exec_driver_sql("DELETE FROM publishers WHERE project_id=?", (project,))
        return {"state": data.state}

    @app.delete("/api/projects/{project_id}")
    def delete_project(project_id: UUID, confirmation: DeletionConfirmation, session: Session = None):
        if confirmation.project_id != project_id:
            raise HTTPException(422, "Project ID confirmation does not match")
        project = str(project_id)
        with write_transaction(engine) as connection:
            _session_user(connection, session, pm=True)
            _require_access(connection, project, session)
            _delete_archived_project(connection, project)
        return {"deleted": True}

    @app.get("/api/registration-requests")
    def registrations(session: Session = None):
        with engine.connect() as connection:
            caller = _session_user(connection, session)
            rows = connection.exec_driver_sql(
                """SELECT r.project_id, r.label, r.approved_at, u.username
                   FROM registration_requests r JOIN users u ON r.user_id=u.id
                   WHERE ? OR r.user_id=? ORDER BY r.approved_at, r.label""", (caller.is_pm, caller.id),
            ).mappings().all()
        return [dict(row) for row in rows]

    @app.post("/api/registration-requests/{project_id}", status_code=201)
    def request_registration(project_id: UUID, data: ProjectLabel, session: Session = None):
        from sqlalchemy.exc import IntegrityError

        identifier, label = str(project_id), data.label.strip()
        if not label:
            raise HTTPException(422, "Project label required")
        try:
            with write_transaction(engine) as connection:
                caller = _session_user(connection, session)
                if connection.exec_driver_sql("SELECT 1 FROM project_state WHERE project_id=?", (identifier,)).scalar_one_or_none():
                    raise HTTPException(409, "Project already registered")
                connection.exec_driver_sql("INSERT INTO registration_requests VALUES(?, ?, ?, NULL)",
                                           (identifier, label, caller.id))
        except IntegrityError as error:
            raise HTTPException(409, "Project registration already requested") from error
        return {"id": project_id}

    @app.put("/api/registration-requests/{project_id}")
    def approve_registration(project_id: UUID, session: Session = None):
        identifier = str(project_id)
        with write_transaction(engine) as connection:
            _session_user(connection, session, pm=True)
            request = connection.exec_driver_sql(
                "SELECT label, user_id FROM registration_requests WHERE project_id=? AND approved_at IS NULL", (identifier,),
            ).one_or_none()
            if request is None:
                raise HTTPException(404, "Registration request not found")
            if connection.exec_driver_sql("SELECT 1 FROM project_state WHERE project_id=?", (identifier,)).scalar_one_or_none():
                raise HTTPException(409, "Project already registered")
            register_project(connection, identifier)
            connection.exec_driver_sql("INSERT INTO project_labels VALUES(?, ?)", (identifier, request.label))
            connection.exec_driver_sql("INSERT INTO memberships VALUES(?, ?)", (identifier, request.user_id))
            connection.exec_driver_sql("UPDATE registration_requests SET approved_at=? WHERE project_id=?",
                                       (datetime.now(timezone.utc).isoformat(), identifier))
        return {"id": project_id}

    @app.put("/api/projects/{project_id}/members/{user_id}", status_code=201)
    def add_member(project_id: UUID, user_id: UUID, session: Session = None):
        from sqlalchemy.exc import IntegrityError

        try:
            with write_transaction(engine) as connection:
                _session_user(connection, session, pm=True)
                connection.exec_driver_sql("INSERT OR IGNORE INTO memberships VALUES (?, ?)", (str(project_id), str(user_id)))
        except IntegrityError as error:
            raise HTTPException(404, "Project or user not found") from error
        return {"id": user_id}

    @app.put("/api/projects/{project_id}/publisher/{user_id}")
    def assign_publisher(project_id: UUID, user_id: UUID, session: Session = None):
        project, developer = str(project_id), str(user_id)
        with write_transaction(engine) as connection:
            caller = _session_user(connection, session, pm=True)
            if developer != caller.id and not connection.exec_driver_sql(
                "SELECT 1 FROM memberships WHERE project_id=? AND user_id=?", (project, developer),
            ).scalar_one_or_none():
                raise HTTPException(404, "Project member not found")
            try:
                project_state(connection, project)
            except KeyError as error:
                raise HTTPException(404, "Project not found") from error
            if connection.exec_driver_sql("SELECT lifecycle FROM project_state WHERE project_id=?", (project,)).scalar_one() != "connected":
                raise HTTPException(409, "Project is not connected")
            token = secrets.token_urlsafe(32)
            connection.exec_driver_sql(
                """INSERT INTO publishers VALUES (?, ?, ?) ON CONFLICT(project_id)
                   DO UPDATE SET user_id=excluded.user_id, token_hash=excluded.token_hash""",
                (project, developer, _secret_hash(token)),
            )
        return {"token": token}

    @app.put("/api/projects/{project_id}/developers/{profile_id}/{user_id:uuid}")
    def link_developer(project_id: UUID, profile_id: UUID, user_id: UUID, session: Session = None):
        project, profile, account = str(project_id), str(profile_id), str(user_id)
        with write_transaction(engine) as connection:
            caller = _session_user(connection, session, pm=True)
            _require_access(connection, project, session)
            if caller.id != account and not connection.exec_driver_sql(
                "SELECT 1 FROM memberships WHERE project_id=? AND user_id=?", (project, account),
            ).scalar_one_or_none():
                raise HTTPException(404, "Project member not found")
            connection.exec_driver_sql(
                """INSERT INTO developer_links VALUES (?, ?, ?) ON CONFLICT(project_id, profile_id)
                   DO UPDATE SET user_id=excluded.user_id""", (project, profile, account),
            )
            profile_identity = f"{project}:{profile}"
            connection.exec_driver_sql(
                """INSERT INTO developer_nicknames (identity, nickname)
                   SELECT ?, nickname FROM developer_nicknames WHERE identity=?
                   ON CONFLICT(identity) DO NOTHING""", (account, profile_identity),
            )
            connection.exec_driver_sql("DELETE FROM developer_nicknames WHERE identity=?", (profile_identity,))
        return {"linked": True}

    @app.put("/api/projects/{project_id}/developers/{profile_id}/nickname")
    def set_developer_nickname(project_id: UUID, profile_id: UUID, data: DeveloperNickname, session: Session = None):
        project, profile = str(project_id), str(profile_id)
        nickname = data.nickname.strip()
        if any(ord(char) < 32 or ord(char) == 127 for char in nickname):
            raise HTTPException(422, "Nickname must fit on one line")
        with write_transaction(engine) as connection:
            _session_user(connection, session, pm=True)
            _require_access(connection, project, session)
            if not connection.exec_driver_sql(
                """SELECT 1 FROM official_records WHERE project_id=? AND kind='work_item'
                   AND json_extract(content, '$.developer.id')=? LIMIT 1""", (project, profile),
            ).scalar_one_or_none():
                raise HTTPException(404, "Developer profile not found")
            account = connection.exec_driver_sql(
                "SELECT user_id FROM developer_links WHERE project_id=? AND profile_id=?", (project, profile),
            ).scalar_one_or_none()
            identity = account or f"{project}:{profile}"
            if nickname:
                connection.exec_driver_sql(
                    """INSERT INTO developer_nicknames VALUES (?, ?)
                       ON CONFLICT(identity) DO UPDATE SET nickname=excluded.nickname""", (identity, nickname),
                )
            else:
                connection.exec_driver_sql("DELETE FROM developer_nicknames WHERE identity=?", (identity,))
        return {"nickname": nickname or None}

    @app.get("/api/projects/{project_id}/publication-state")
    def publication_state(project_id: UUID, authorization: Authorization = None):
        project = str(project_id)
        with engine.connect() as connection:
            connection.exec_driver_sql("BEGIN")
            _publisher(connection, project, authorization)
            state = project_state(connection, project)
            rows = connection.exec_driver_sql(
                """SELECT kind, record_id AS id, content_hash AS hash FROM official_records
                   WHERE project_id=? ORDER BY kind, record_id""", (project,),
            ).mappings().all()
        return dict(state, records=[dict(row) for row in rows])

    @app.get("/api/projects/{project_id}/records")
    def official_records(project_id: UUID, session: Session = None, query: str = "", offset: int = 0):
        project = str(project_id)
        if len(query) > 200 or "\x00" in query or offset < 0:
            raise HTTPException(422, "Invalid search request")
        predicates = ["official_records.project_id=?"]
        parameters = [project]
        for part in query.split():
            if len(part) < 3:
                predicates.append("instr(lower(content), lower(?))>0")
                parameters.append(part)
            else:
                predicates.append("record_number IN (SELECT rowid FROM official_search WHERE official_search MATCH ?)")
                parameters.append('"' + part.replace('"', '""') + '"')
        with engine.connect() as connection:
            connection.exec_driver_sql("BEGIN")
            _require_access(connection, project, session)
            rows = connection.exec_driver_sql(
                "SELECT kind, record_id, content FROM official_records" +
                " WHERE " + " AND ".join(predicates) + " ORDER BY kind, record_id LIMIT 100 OFFSET ?",
                (*parameters, offset),
            ).all()
            links = {row.profile_id: row for row in connection.exec_driver_sql(
                """SELECT d.profile_id, d.user_id, a.appearance FROM developer_links d
                   LEFT JOIN avatar_preferences a ON a.user_id=d.user_id WHERE d.project_id=?""", (project,),
            )}
            nicknames = dict(connection.exec_driver_sql(
                """SELECT identity, nickname FROM developer_nicknames
                   WHERE identity LIKE ? OR identity IN (
                       SELECT user_id FROM developer_links WHERE project_id=?
                   )""", (project + ":%", project),
            ).all())
            acknowledged = set(connection.exec_driver_sql(
                "SELECT target_id FROM acknowledgements WHERE project_id=?", (project,),
            ).scalars())
            work_ids = [row.record_id for row in rows if row.kind == "work_item"]
            provenance = {}
            if work_ids:
                placeholders = ",".join("?" for _ in work_ids)
                entries = connection.exec_driver_sql(
                    """WITH RECURSIVE live(id) AS (
                       SELECT head FROM project_state WHERE project_id=? UNION ALL
                       SELECT p.parent FROM publications p JOIN live ON live.id=p.id WHERE p.project_id=?
                       ) SELECT c.record_id, p.published_at, u.username FROM publication_changes c
                       JOIN live ON live.id=c.publication_id
                       JOIN publications p ON p.project_id=c.project_id AND p.id=c.publication_id
                       JOIN users u ON u.id=p.publisher_id
                       WHERE c.project_id=? AND c.kind='work_item' AND c.record_id IN (""" + placeholders + ")",
                    (project, project, project, *work_ids),
                ).all()
                provenance = {entry.record_id: {"publisher": entry.username, "published_at": entry.published_at} for entry in entries}
        result = []
        for row in rows:
            content = json.loads(row.content)
            profile = (content.get("developer") or {}).get("id")
            link = links.get(profile)
            identity = link.user_id if link else f"{project}:{profile}"
            result.append({"kind": row.kind, "id": row.record_id, "content": content,
                           "developer_account": link.user_id if link else None,
                           "developer_nickname": nicknames.get(identity),
                           "developer_appearance": link.appearance if link else None,
                           "acknowledged": row.kind == "work_item" and row.record_id in acknowledged,
                           "publication": provenance.get(row.record_id)})
        return result

    @app.post("/api/projects/{project_id}/publications", status_code=201)
    def publication(project_id: UUID, package: Package, authorization: Authorization = None):
        project = str(project_id)
        try:
            with write_transaction(engine) as connection:
                publisher = _publisher(connection, project, authorization)
                return publish(connection, project, publisher, package.model_dump(by_alias=True))
        except PublicationConflict as error:
            raise HTTPException(409, str(error)) from error
        except ValueError as error:
            raise HTTPException(422, str(error)) from error

    @app.get("/api/projects/{project_id}/publications")
    def publication_history(project_id: UUID, session: Session = None):
        project = str(project_id)
        with engine.connect() as connection:
            connection.exec_driver_sql("BEGIN")
            _require_access(connection, project, session)
            rows = connection.exec_driver_sql(
                """WITH RECURSIVE current(id) AS (
                   SELECT head FROM project_state WHERE project_id=? UNION ALL
                   SELECT p.parent FROM publications p JOIN current c ON p.id=c.id WHERE p.project_id=?
                   ) SELECT p.id, p.parent, p.published_at, p.message, p.revision, u.username AS publisher,
                   EXISTS (SELECT 1 FROM current WHERE current.id=p.id) AS active
                   FROM publications p JOIN users u ON u.id=p.publisher_id WHERE p.project_id=?
                   ORDER BY p.revision DESC LIMIT 100""", (project, project, project),
            ).mappings().all()
            state = project_state(connection, project)
        return {**state, "history": [dict(row) for row in rows]}

    @app.post("/api/projects/{project_id}/restorations")
    def restoration(project_id: UUID, request: Restoration, session: Session = None):
        try:
            with write_transaction(engine) as connection:
                caller = _session_user(connection, session, pm=True)
                return restore(connection, str(project_id), caller.id, str(request.head) if request.head else None, request.revision)
        except PublicationConflict as error:
            raise HTTPException(409, str(error)) from error
        except KeyError as error:
            raise HTTPException(404, "Project not found") from error

    from fastapi.staticfiles import StaticFiles

    collaboration.mount(app, engine, _require_access, _session_user)
    frontend = Path(__file__).with_name("static")
    if (frontend / "index.html").is_file():
        app.mount("/", StaticFiles(directory=frontend, html=True), name="frontend")
    return app


def app_factory():
    return create_app(Path(os.environ["SPECTHREAD_TEAM_DB"]))
