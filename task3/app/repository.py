"""All SQL lives here. Plain, parameterised SQL: no string formatting of values."""

from decimal import Decimal

from sqlalchemy import Connection, text

_TRANSFER_SELECT = """
    SELECT t.id, t.customer_id, t.recipient_id, r.full_name AS recipient_name,
           t.amount, t.fee, t.total, t.currency, t.status, t.created_at, t.updated_at
    FROM transfers t
    JOIN recipients r ON r.id = t.recipient_id
"""


def _now(conn: Connection) -> str:
    """SQL for 'current time' in the database's own clock."""
    if conn.dialect.name == "sqlite":  # tests only
        return "strftime('%Y-%m-%dT%H:%M:%fZ', 'now')"
    return "now()"


def customer_exists(conn: Connection, customer_id: int) -> bool:
    row = conn.execute(
        text("SELECT 1 FROM customers WHERE id = :id"), {"id": customer_id}
    ).first()
    return row is not None


def recipient_belongs_to(conn: Connection, recipient_id: int, customer_id: int) -> bool:
    row = conn.execute(
        text("SELECT 1 FROM recipients WHERE id = :rid AND customer_id = :cid"),
        {"rid": recipient_id, "cid": customer_id},
    ).first()
    return row is not None


def insert_transfer(
    conn: Connection,
    customer_id: int,
    recipient_id: int,
    amount: Decimal,
    fee: Decimal,
    total: Decimal,
) -> int:
    return conn.execute(
        text(
            """
            INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status)
            VALUES (:cid, :rid, :amount, :fee, :total, 'PENDING')
            RETURNING id
            """
        ),
        {"cid": customer_id, "rid": recipient_id, "amount": amount, "fee": fee, "total": total},
    ).scalar_one()


def get_transfer(conn: Connection, transfer_id: int) -> dict | None:
    row = conn.execute(
        text(_TRANSFER_SELECT + " WHERE t.id = :id"), {"id": transfer_id}
    ).mappings().first()
    return dict(row) if row else None


def cancel_if_pending(conn: Connection, transfer_id: int) -> bool:
    """Cancel in ONE statement, so two requests racing can't both succeed,
    and a transfer paid a millisecond ago can't be cancelled."""
    result = conn.execute(
        text(
            f"""
            UPDATE transfers
               SET status = 'CANCELLED', updated_at = {_now(conn)}
             WHERE id = :id AND status = 'PENDING'
            """
        ),
        {"id": transfer_id},
    )
    return result.rowcount == 1


def list_customer_transfers(
    conn: Connection, customer_id: int, status: str | None = None
) -> list[dict]:
    sql = _TRANSFER_SELECT + " WHERE t.customer_id = :cid"
    params: dict = {"cid": customer_id}
    if status is not None:
        sql += " AND t.status = :status"
        params["status"] = status
    sql += " ORDER BY t.created_at DESC, t.id DESC"
    return [dict(r) for r in conn.execute(text(sql), params).mappings()]


def list_customers(conn: Connection) -> list[dict]:
    rows = conn.execute(text("SELECT id, full_name, email FROM customers ORDER BY full_name"))
    return [dict(r) for r in rows.mappings()]


def list_recipients(conn: Connection, customer_id: int) -> list[dict]:
    rows = conn.execute(
        text(
            "SELECT id, customer_id, full_name, country_code FROM recipients "
            "WHERE customer_id = :cid ORDER BY full_name"
        ),
        {"cid": customer_id},
    )
    return [dict(r) for r in rows.mappings()]


def ping(conn: Connection) -> None:
    conn.execute(text("SELECT 1"))
