from alembic import context
from app.config import Settings
from app.db import Database

engine = Database(context.config.attributes.get("url") or Settings().url).engine
with engine.begin() as connection:
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
