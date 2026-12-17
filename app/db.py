from contextlib import contextmanager
from pathlib import Path
import random
import time
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError
from app.config import ROOT


class Store:
    def __init__(self, conn):
        self.conn = conn

    def run(self, sql, *args):
        return self.conn.exec_driver_sql(sql, args)

    def one(self, sql, *args):
        row = self.run(sql, *args).mappings().first()
        return dict(row) if row else None

    def all(self, sql, *args):
        return [dict(row) for row in self.run(sql, *args).mappings()]


class Database:
    def __init__(self, url):
        self.url = url
        path = make_url(url)
        if (
            path.drivername != "sqlite"
            or not path.database
            or path.database == ":memory:"
        ):
            raise ValueError("Use a file-backed SQLite URL")
        Path(path.database).parent.mkdir(parents=True, exist_ok=True)
        self.engine = create_engine(
            url,
            connect_args={"timeout": 3, "check_same_thread": False},
            hide_parameters=True,
        )

        @event.listens_for(self.engine, "connect")
        def foreign_keys(conn, _):
            conn.execute("PRAGMA foreign_keys=ON")

    def migrate(self):
        cfg = Config(str(ROOT / "alembic.ini"))
        cfg.attributes["url"] = self.url
        command.upgrade(cfg, "head")

    @contextmanager
    def read(self):
        with self.engine.connect() as conn:
            yield Store(conn)

    def write(self, work):
        for attempt in range(3):
            try:
                with self.engine.begin() as conn:
                    conn.exec_driver_sql("BEGIN IMMEDIATE")
                    return work(Store(conn))
            except OperationalError as exc:
                if attempt == 2 or not any(
                    word in str(exc.orig).lower()
                    for word in ("locked", "busy", "temporar")
                ):
                    raise
                time.sleep(random.uniform(0.015, 0.04) * 2**attempt)
