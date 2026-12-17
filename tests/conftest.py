import pytest
from fastapi.testclient import TestClient
from app.api import create_app
from app.config import Settings
from app.workflow import Workflow
from evaluation.runner import Clock


@pytest.fixture
def demo(tmp_path):
    clock = Clock()
    s = Settings(
        url="sqlite:///" + (tmp_path / "crm.db").as_posix(),
        provider="mock",
        token="test",
        followup=8,
        clarify=60,
    )
    flow = Workflow(s, clock=clock)
    flow.db.migrate()
    with TestClient(
        create_app(flow), headers={"Authorization": "Bearer test"}
    ) as client:
        yield flow, clock, client
    flow.db.engine.dispose()
