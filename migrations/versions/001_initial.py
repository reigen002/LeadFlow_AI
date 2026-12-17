from pathlib import Path
from alembic import op

revision = "001"
down_revision = None


def upgrade():
    schema = Path(__file__).resolve().parents[1] / "001.sql"
    for statement in schema.read_text().split(";"):
        if statement.strip():
            op.execute(statement)


def downgrade():
    for table in (
        "calls",
        "errors",
        "handovers",
        "bookings",
        "deliveries",
        "outbox",
        "jobs",
        "messages",
        "activity",
        "scores",
        "qualifications",
        "events",
        "identities",
        "leads",
    ):
        op.drop_table(table)
