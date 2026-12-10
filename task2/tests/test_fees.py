from decimal import Decimal

import pytest

from wiremit_fees import calculate_fee, calculate_total


# The five cases from the brief.
@pytest.mark.parametrize(
    "amount, expected_fee",
    [
        ("10.00", "2.00"),
        ("50.00", "2.00"),
        ("66.67", "2.00"),
        ("100.00", "3.00"),
        ("1000.00", "30.00"),
    ],
)
def test_brief_cases(amount, expected_fee):
    assert calculate_fee(Decimal(amount)) == Decimal(expected_fee)


def test_fee_always_has_two_decimal_places():
    # The old version returned an int (round() with no digits): 3, not 3.00.
    assert str(calculate_fee("100")) == "3.00"
    assert str(calculate_fee("10")) == "2.00"


def test_rate_is_three_percent_not_thirty():
    # Old bug: amount * 0.3. That gives 30.00 on 100.
    assert calculate_fee("200.00") == Decimal("6.00")


def test_minimum_fee_is_applied():
    # Old bug: `fee == 2` compared and threw the result away.
    # 3% of 20 is 0.60, so the minimum applies.
    assert calculate_fee("20.00") == Decimal("2.00")


@pytest.mark.parametrize(
    "amount, expected_fee",
    [
        ("66.66", "2.00"),   # 1.9998 -> under the minimum
        ("66.84", "2.01"),   # 2.0052 -> first amount above the minimum
        ("75.00", "2.25"),   # cents are kept, not rounded to whole dollars
        ("250.00", "7.50"),
    ],
)
def test_around_the_minimum_and_cents(amount, expected_fee):
    assert calculate_fee(amount) == Decimal(expected_fee)


def test_half_cent_rounds_up():
    # 75.50 * 3% = 2.265 exactly. Banker's rounding (Python's round()) gives
    # 2.26; the usual money rule, half up, gives 2.27.
    assert calculate_fee("75.50") == Decimal("2.27")
    # 150.50 * 3% = 4.515 -> 4.52 (half to even would also give 4.52)
    assert calculate_fee("150.50") == Decimal("4.52")


@pytest.mark.parametrize("amount", [100, 100.0, "100", "100.00", Decimal("100")])
def test_accepts_common_numeric_inputs(amount):
    assert calculate_fee(amount) == Decimal("3.00")


def test_float_input_is_not_distorted():
    assert calculate_fee(66.67) == Decimal("2.00")
    assert calculate_total(66.67) == Decimal("68.67")


@pytest.mark.parametrize("amount", [0, "-5", Decimal("-0.01")])
def test_rejects_zero_and_negative(amount):
    with pytest.raises(ValueError):
        calculate_fee(amount)


@pytest.mark.parametrize("amount", ["abc", "", "NaN", "Infinity"])
def test_rejects_non_numbers(amount):
    with pytest.raises(ValueError):
        calculate_fee(amount)


@pytest.mark.parametrize("amount", [None, True, [100]])
def test_rejects_wrong_types(amount):
    with pytest.raises(TypeError):
        calculate_fee(amount)


@pytest.mark.parametrize(
    "amount, expected_total",
    [("10.00", "12.00"), ("100.00", "103.00"), ("1000.00", "1030.00"), ("120", "123.60")],
)
def test_total_is_amount_plus_fee(amount, expected_total):
    assert calculate_total(amount) == Decimal(expected_total)
