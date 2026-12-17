from decimal import Decimal

import pytest

from calculator import calculate_line, calculate_total
from customers import create_customer
from price_library import create_price_item
from quote import build_quote
from quote_storage import load_quote, save_quote


def test_save_quote_returns_path_string(tmp_path):
    customer = create_customer("Jane Doe", "555-0100", "jane@example.com", "123 Main Street")
    item = create_price_item("Tiling", 123, "m2")
    line = calculate_line(item, 15)
    quote = build_quote(customer, [line], calculate_total([line]))

    quote_path = tmp_path / "quote.json"
    result = save_quote(quote, quote_path)

    assert result == str(quote_path)


def test_save_quote_writes_money_as_strings(tmp_path):
    customer = create_customer("Jane Doe", "555-0100", "jane@example.com", "123 Main Street")
    item = create_price_item("Tiling", 123, "m2")
    line = calculate_line(item, 15)
    quote = build_quote(customer, [line], calculate_total([line]))

    quote_path = tmp_path / "quote.json"
    save_quote(quote, quote_path)

    text = quote_path.read_text(encoding="utf-8")
    assert '"total": "1845"' in text
    assert '"subtotal": "1845"' in text
    assert '"quantity": 15' in text


def test_save_quote_preserves_other_fields(tmp_path):
    line = {
        "name": "Tiling",
        "unit": "m2",
        "quantity": 15,
        "subtotal": Decimal("1845"),
        "unit_cost": Decimal("123"),
        "margin": Decimal("0"),
        "internal_notes": "Use premium adhesive",
    }
    customer = create_customer("Jane Doe", "555-0100", "jane@example.com", "123 Main Street")
    quote = build_quote(customer, [line], Decimal("1845"))

    quote_path = tmp_path / "quote.json"
    save_quote(quote, quote_path)

    text = quote_path.read_text(encoding="utf-8")
    assert "Use premium adhesive" in text
    assert '"unit_cost": "123"' in text
    assert '"margin": "0"' in text


def test_load_quote_restores_decimals(tmp_path):
    customer = create_customer("Jane Doe", "555-0100", "jane@example.com", "123 Main Street")
    item = create_price_item("Tiling", 123, "m2")
    line = calculate_line(item, 15)
    quote = build_quote(customer, [line], calculate_total([line]))

    quote_path = tmp_path / "quote.json"
    save_quote(quote, quote_path)

    loaded = load_quote(quote_path)
    assert isinstance(loaded["total"], Decimal)
    assert loaded["total"] == Decimal("1845")
    assert isinstance(loaded["lines"][0]["subtotal"], Decimal)
    assert loaded["lines"][0]["subtotal"] == Decimal("1845")


def test_load_quote_restores_internal_money_fields(tmp_path):
    line = {
        "name": "Tiling",
        "unit": "m2",
        "quantity": 15,
        "subtotal": Decimal("1845"),
        "unit_cost": Decimal("123"),
        "margin": Decimal("0"),
        "internal_notes": "Use premium adhesive",
    }
    customer = create_customer("Jane Doe", "555-0100", "jane@example.com", "123 Main Street")
    quote = build_quote(customer, [line], Decimal("1845"))

    quote_path = tmp_path / "quote.json"
    save_quote(quote, quote_path)

    loaded = load_quote(quote_path)
    loaded_line = loaded["lines"][0]
    assert isinstance(loaded_line["subtotal"], Decimal)
    assert loaded_line["subtotal"] == Decimal("1845")
    assert isinstance(loaded_line["unit_cost"], Decimal)
    assert loaded_line["unit_cost"] == Decimal("123")
    assert isinstance(loaded_line["margin"], Decimal)
    assert loaded_line["margin"] == Decimal("0")
    assert loaded_line["internal_notes"] == "Use premium adhesive"


def test_quote_round_trip_with_empty_lines(tmp_path):
    customer = create_customer("Jane Doe", "555-0100", "jane@example.com", "123 Main Street")
    quote = build_quote(customer, [], Decimal("0"))

    quote_path = tmp_path / "quote.json"
    save_quote(quote, quote_path)

    loaded = load_quote(quote_path)
    assert loaded["lines"] == []
    assert isinstance(loaded["total"], Decimal)
    assert loaded["total"] == Decimal("0")
