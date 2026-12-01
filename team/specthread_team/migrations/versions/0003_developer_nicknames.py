"""Add PM-managed display names outside official publication data."""
from alembic import op

revision = "0003_developer_nicknames"
down_revision = "0002_project_lifecycle"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        "CREATE TABLE developer_nicknames (identity TEXT PRIMARY KEY, nickname TEXT NOT NULL)"
    )
