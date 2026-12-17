"""Store bounded model output inside the private CRM audit trail."""

from alembic import op
import sqlalchemy as sa

revision = "002"
down_revision = "001"


def upgrade():
    op.add_column("calls", sa.Column("input_sha256", sa.String(64), nullable=True))
    op.add_column("calls", sa.Column("model_output", sa.Text(), nullable=True))


def downgrade():
    op.drop_column("calls", "model_output")
    op.drop_column("calls", "input_sha256")
