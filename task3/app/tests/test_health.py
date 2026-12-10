from fastapi.testclient import TestClient

from app.db import make_engine
from app.main import create_app


def test_health_ok(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_health_reports_unreachable_database(tmp_path):
    # A SQLite file inside a folder that doesn't exist can never be opened.
    broken = make_engine(f"sqlite:///{tmp_path / 'missing-dir' / 'db.sqlite'}")
    with TestClient(create_app(broken)) as client:
        res = client.get("/health")
    assert res.status_code == 503
    assert res.json()["status"] == "error"
