"""Add a reversible connection and archive state to the project registry."""
from alembic import op

revision = "0002_project_lifecycle"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        "ALTER TABLE project_state ADD COLUMN lifecycle TEXT NOT NULL DEFAULT 'connected' "
        "CHECK(lifecycle IN ('connected', 'disconnected', 'archived'))"
    )
    op.execute(
        "CREATE TABLE avatar_preferences(user_id TEXT PRIMARY KEY REFERENCES users(id), "
        "appearance INTEGER NOT NULL CHECK(appearance BETWEEN 0 AND 7))"
    )
