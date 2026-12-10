"""Wiremit transfers API (Task 3)."""

import logging

from fastapi import Depends, FastAPI, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import Connection, Engine
from sqlalchemy.exc import SQLAlchemyError

from wiremit_fees import calculate_fee

from . import repository as repo
from .config import cors_origins, database_url
from .db import get_conn, make_engine
from .errors import bad_request, conflict, not_found, register_error_handlers
from .schemas import Customer, Recipient, Transfer, TransferCreate, TransferStatus

log = logging.getLogger("wiremit")

ERROR_RESPONSES = {
    400: {"description": "Invalid input"},
    404: {"description": "Not found"},
}


def create_app(engine: Engine | None = None) -> FastAPI:
    app = FastAPI(
        title="Wiremit Transfers API",
        version="1.0.0",
        description="Send USD to saved recipients. Fee: 3% of the amount, minimum USD 2.00.",
    )
    app.state.engine = engine or make_engine(database_url())

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins(),
        allow_methods=["GET", "POST", "PATCH"],
        allow_headers=["Content-Type"],
    )
    register_error_handlers(app)

    # ------------------------------------------------------------------ health
    @app.get("/health", tags=["ops"])
    def health():
        try:
            with app.state.engine.connect() as conn:
                repo.ping(conn)
        except SQLAlchemyError as exc:
            log.error("Health check failed: %s", exc)
            return JSONResponse(
                {"status": "error", "message": "Database is unreachable"},
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return {"status": "ok"}

    # --------------------------------------------------------------- transfers
    @app.post(
        "/transfers",
        response_model=Transfer,
        status_code=status.HTTP_201_CREATED,
        tags=["transfers"],
        responses={400: ERROR_RESPONSES[400]},
    )
    def create_transfer(body: TransferCreate, conn: Connection = Depends(get_conn)):
        if not repo.customer_exists(conn, body.customer_id):
            raise bad_request(f"Customer {body.customer_id} does not exist.")
        if not repo.recipient_belongs_to(conn, body.recipient_id, body.customer_id):
            raise bad_request(
                f"Recipient {body.recipient_id} is not one of customer "
                f"{body.customer_id}'s saved recipients."
            )

        fee = calculate_fee(body.amount)
        total = body.amount + fee
        transfer_id = repo.insert_transfer(
            conn, body.customer_id, body.recipient_id, body.amount, fee, total
        )
        log.info("Created transfer %s for customer %s", transfer_id, body.customer_id)
        return repo.get_transfer(conn, transfer_id)

    @app.get(
        "/transfers/{transfer_id}",
        response_model=Transfer,
        tags=["transfers"],
        responses=ERROR_RESPONSES,
    )
    def get_transfer(transfer_id: int, conn: Connection = Depends(get_conn)):
        transfer = repo.get_transfer(conn, transfer_id)
        if transfer is None:
            raise not_found(f"Transfer {transfer_id} does not exist.")
        return transfer

    @app.patch(
        "/transfers/{transfer_id}/cancel",
        response_model=Transfer,
        tags=["transfers"],
        responses={**ERROR_RESPONSES, 409: {"description": "Transfer is not PENDING"}},
    )
    def cancel_transfer(transfer_id: int, conn: Connection = Depends(get_conn)):
        if repo.cancel_if_pending(conn, transfer_id):
            log.info("Cancelled transfer %s", transfer_id)
            return repo.get_transfer(conn, transfer_id)

        # Nothing was updated: either it doesn't exist or it isn't PENDING.
        transfer = repo.get_transfer(conn, transfer_id)
        if transfer is None:
            raise not_found(f"Transfer {transfer_id} does not exist.")
        raise conflict(
            f"Transfer {transfer_id} is {transfer['status']}; only PENDING transfers can be cancelled."
        )

    # --------------------------------------------------------------- customers
    @app.get(
        "/customers/{customer_id}/transfers",
        response_model=list[Transfer],
        tags=["customers"],
        responses=ERROR_RESPONSES,
    )
    def list_customer_transfers(
        customer_id: int,
        status_param: str | None = Query(None, alias="status", description="PENDING, PAID, FAILED or CANCELLED"),
        conn: Connection = Depends(get_conn),
    ):
        status_filter = None
        if status_param is not None:
            status_filter = status_param.strip().upper()
            allowed = [s.value for s in TransferStatus]
            if status_filter not in allowed:
                raise bad_request(f"status must be one of {', '.join(allowed)}.")

        if not repo.customer_exists(conn, customer_id):
            raise not_found(f"Customer {customer_id} does not exist.")
        return repo.list_customer_transfers(conn, customer_id, status_filter)

    # Extras (not in the brief) so the web and mobile apps can offer pickers.
    @app.get("/customers", response_model=list[Customer], tags=["customers"])
    def list_customers(conn: Connection = Depends(get_conn)):
        return repo.list_customers(conn)

    @app.get(
        "/customers/{customer_id}/recipients",
        response_model=list[Recipient],
        tags=["customers"],
        responses=ERROR_RESPONSES,
    )
    def list_recipients(customer_id: int, conn: Connection = Depends(get_conn)):
        if not repo.customer_exists(conn, customer_id):
            raise not_found(f"Customer {customer_id} does not exist.")
        return repo.list_recipients(conn, customer_id)

    return app


# `uvicorn app.main:app` imports this. Building the engine does not connect,
# so the app starts even before the database is up (see /health).
app = create_app()
