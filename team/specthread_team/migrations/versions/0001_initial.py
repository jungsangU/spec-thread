"""Initial Team publication, identity and collaboration tables."""
from alembic import op

from specthread_team.api import install_accounts
from specthread_team.publications import install_publications

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    connection = op.get_bind()
    install_publications(connection)
    install_accounts(connection)
