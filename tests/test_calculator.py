from decimal import Decimal

import pytest

from calculator import calculate_line, calculate_total


TILING = {"name": "Tiling", "unit_price": 123, "unit": "m2"}
PAINT = {"name": "Paint", "unit_price": "19.99", "unit": "litre"}


def test_calculate_line_returns_expected_dict():
    assert calculate_line(TILING, 15) == {
        "name": "Tiling",
        "unit": "m2",
        "quantity": 15,
        "subtotal": Decimal("1845"),
    }


def test_calculate_line_allows_zero_quantity():
    assert calculate_line(TILING, 0)["subtotal"] == Decimal("0")


def test_calculate_line_handles_decimal_string_price():
    assert calculate_line(PAINT, 3)["subtotal"] == Decimal("59.97")


def test_calculate_line_rejects_negative_quantity():
    with pytest.raises(ValueError, match="quantity cannot be negative"):
        calculate_line(TILING, -1)


def test_calculate_line_rejects_negative_unit_price():
    bad_item = {"name": "Bad", "unit_price": -5, "unit": "m2"}
    with pytest.raises(ValueError, match="unit_price cannot be negative"):
        calculate_line(bad_item, 2)


def test_calculate_total_sums_subtotals():
    lines = [calculate_line(TILING, 15), calculate_line(PAINT, 3)]
    assert calculate_total(lines) == Decimal("1904.97")


def test_calculate_total_returns_decimal():
    lines = [calculate_line(TILING, 15)]
    assert isinstance(calculate_total(lines), Decimal)


def test_calculate_total_of_empty_list_is_zero():
    assert calculate_total([]) == Decimal("0")


def test_calculate_total_of_single_line():
    line = calculate_line(PAINT, 3)
    assert calculate_total([line]) == Decimal("59.97")
