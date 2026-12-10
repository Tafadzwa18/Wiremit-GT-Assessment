"""Test fixtures.

Each test gets a brand-new, empty database:
  * TEST_DATABASE_URL set (CI)  -> that PostgreSQL, built from task1/schema.sql
  * otherwise                    -> a temporary SQLite file (tests/sqlite_schema.sql)
"""

import os
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db import make_engine
from app.main import create_app

HERE = Path(__file__).resolve().parent
PG_SCHEMA = HERE.parents[1] / "task1" / "schema.sql"
SQLITE_SCHEMA = HERE / "sqlite_schema.sql"

# Store datetimes as ISO-8601 text in SQLite (Python 3.12 deprecates the default).
sqlite3.register_adapter(datetime, lambda d: d.isoformat())


def _build_database(tmp_path):
    url = os.getenv("TEST_DATABASE_URL")
    if url:
        engine = make_engine(url)
        script = PG_SCHEMA.read_text(encoding="utf-8")  # starts with DROP TABLE IF EXISTS
        raw = engine.raw_connection()
        try:
            raw.cursor().execute(script)
            raw.commit()
        finally:
            raw.close()
        return engine

    engine = make_engine(f"sqlite:///{tmp_path / 'test.db'}")
    raw = engine.raw_connection()
    try:
        raw.driver_connection.executescript(SQLITE_SCHEMA.read_text(encoding="utf-8"))
    finally:
        raw.close()
    return engine


@pytest.fixture
def engine(tmp_path):
    engine = _build_database(tmp_path)
    yield engine
    engine.dispose()


@pytest.fixture
def seed(engine):
    """Two customers with one recipient each, plus a third with none.

    Returns the ids so tests never rely on hard-coded numbers.
    """
    def insert(conn, sql, **params):
        return conn.execute(text(sql + " RETURNING id"), params).scalar_one()

    with engine.begin() as conn:
        alice = insert(conn, "INSERT INTO customers (full_name, email) VALUES ('Tendai Moyo', 'tendai@example.com')")
        bob = insert(conn, "INSERT INTO customers (full_name, email) VALUES ('Rudo Chikwanha', 'rudo@example.com')")
        carol = insert(conn, "INSERT INTO customers (full_name, email) VALUES ('Nyasha Mutasa', 'nyasha@example.com')")
        alice_r = insert(conn, "INSERT INTO recipients (customer_id, full_name) VALUES (:c, 'Chipo Moyo')", c=alice)
        bob_r = insert(conn, "INSERT INTO recipients (customer_id, full_name) VALUES (:c, 'Tatenda Chikwanha')", c=bob)

    return {"alice": alice, "bob": bob, "carol": carol, "alice_r": alice_r, "bob_r": bob_r}


@pytest.fixture
def add_transfer(engine):
    """Insert a transfer directly (bypassing the API), e.g. one that is PAID."""
    def _add(customer_id, recipient_id, amount="100.00", fee="3.00", status="PENDING", hours_ago=0):
        created = datetime.now(timezone.utc) - timedelta(hours=hours_ago)
        total = f"{float(amount) + float(fee):.2f}"
        with engine.begin() as conn:
            return conn.execute(
                text(
                    "INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status, created_at, updated_at) "
                    "VALUES (:c, :r, CAST(:a AS NUMERIC(12,2)), CAST(:f AS NUMERIC(12,2)), CAST(:t AS NUMERIC(12,2)), :s, :d, :d) "
                    "RETURNING id"
                ),
                {"c": customer_id, "r": recipient_id, "a": amount, "f": fee, "t": total, "s": status, "d": created},
            ).scalar_one()
    return _add


@pytest.fixture
def client(engine):
    with TestClient(create_app(engine)) as c:
        yield c
