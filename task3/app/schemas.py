"""Request and response bodies. JSON uses camelCase, Python uses snake_case."""

from datetime import datetime
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel

from wiremit_fees import CENT, MAX_AMOUNT, MIN_AMOUNT


class TransferStatus(str, Enum):
    PENDING = "PENDING"
    PAID = "PAID"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class CamelModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class TransferCreate(CamelModel):
    model_config = ConfigDict(alias_generator=to_camel, extra="forbid")

    # strict: "1" and true are rejected, not quietly turned into 1.
    customer_id: int = Field(gt=0, strict=True, description="ID of the sending customer")
    recipient_id: int = Field(gt=0, strict=True, description="ID of one of the customer's recipients")
    amount: Decimal = Field(
        description="Amount in USD, 10.00 to 1000.00, at most 2 decimal places",
        examples=["100.00"],
    )

    @field_validator("amount", mode="before")
    @classmethod
    def _amount_is_number(cls, value):
        if isinstance(value, bool) or not isinstance(value, (int, float, str, Decimal)):
            raise ValueError("amount must be a number, e.g. 100 or \"100.00\"")
        if isinstance(value, float):
            value = str(value)  # 66.67 -> "66.67", not 66.670000000000001705...
        return value

    @field_validator("amount")
    @classmethod
    def _amount_in_range(cls, value: Decimal) -> Decimal:
        if not value.is_finite():
            raise ValueError("amount must be a finite number")
        if value != value.quantize(CENT):
            raise ValueError("amount can have at most 2 decimal places")
        if not MIN_AMOUNT <= value <= MAX_AMOUNT:
            raise ValueError(f"amount must be between USD {MIN_AMOUNT} and USD {MAX_AMOUNT}")
        return value.quantize(CENT)


def _money(value) -> Decimal:
    # PostgreSQL returns Decimal already; SQLite (tests) returns float.
    return Decimal(str(value)).quantize(CENT)


class Transfer(CamelModel):
    id: int
    customer_id: int
    recipient_id: int
    recipient_name: str
    amount: Decimal
    fee: Decimal
    total: Decimal
    currency: str
    status: TransferStatus
    created_at: datetime
    updated_at: datetime

    @field_validator("amount", "fee", "total", mode="before")
    @classmethod
    def _two_decimal_places(cls, value) -> Decimal:
        return _money(value)


class Customer(CamelModel):
    id: int
    full_name: str
    email: str


class Recipient(CamelModel):
    id: int
    customer_id: int
    full_name: str
    country_code: str
