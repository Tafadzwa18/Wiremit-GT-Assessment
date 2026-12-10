from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

FEE_RATE = Decimal("0.03")
MIN_FEE = Decimal("2.00")
MIN_AMOUNT = Decimal("10.00")
MAX_AMOUNT = Decimal("1000.00")
CENT = Decimal("0.01")

__all__ = [
    "FEE_RATE",
    "MIN_FEE",
    "MIN_AMOUNT",
    "MAX_AMOUNT",
    "CENT",
    "to_money",
    "calculate_fee",
    "calculate_total",
]

def to_money(value) -> Decimal:
    # Convert int / str / Decimal / float to an exact Decimal.
    if isinstance(value, bool):  # bool is a subclass of int; True is not $1
        raise TypeError("amount must be a number, not a boolean")
    if isinstance(value, float):
        value = str(value)
    if not isinstance(value, (int, str, Decimal)):
        raise TypeError(f"amount must be a number, got {type(value).__name__}")
    try:
        money = Decimal(value)
    except InvalidOperation:
        raise ValueError(f"amount is not a valid number: {value!r}") from None
    if not money.is_finite():
        raise ValueError("amount must be a finite number")
    return money


def calculate_fee(amount) -> Decimal:
    amount = to_money(amount)
    if amount <= 0:
        raise ValueError("amount must be greater than zero")

    fee = (amount * FEE_RATE).quantize(CENT, rounding=ROUND_HALF_UP)
    return max(fee, MIN_FEE)


def calculate_total(amount) -> Decimal:
    # Return what the customer pays: amount + fee, to the cent."""
    amount = to_money(amount)
    return (amount + calculate_fee(amount)).quantize(CENT)

