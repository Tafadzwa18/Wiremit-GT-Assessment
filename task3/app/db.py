"""Database engine and per-request connection."""

import sqlite3
from collections.abc import Iterator
from decimal import Decimal

from fastapi import Request
from sqlalchemy import Connection, Engine, create_engine, event


def make_engine(url: str) -> Engine:
    if url.startswith("sqlite"):
        # SQLite is only used by the tests when no PostgreSQL is available.
        # sqlite3 can't bind Decimal; store it as exact text, not a float.
        sqlite3.register_adapter(Decimal, str)
        engine = create_engine(url, connect_args={"check_same_thread": False})

        @event.listens_for(engine, "connect")
        def _enable_foreign_keys(dbapi_conn, _record):
            dbapi_conn.execute("PRAGMA foreign_keys = ON")

        return engine

    return create_engine(
        url,
        pool_pre_ping=True,   # drop dead connections (e.g. after a DB restart)
        pool_size=5,
        max_overflow=5,
        connect_args={"connect_timeout": 3},  # /health fails fast, not after minutes
    )


def get_conn(request: Request) -> Iterator[Connection]:
    """One transaction per request: committed on success, rolled back on error."""
    with request.app.state.engine.begin() as conn:
        yield conn
