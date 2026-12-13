from decimal import Decimal

from quote import build_quote, customer_view


CUSTOMER = {
    "name": "Jane Doe",
    "phone": "555-0100",
    "email": "jane@example.com",
    "address": "123 Main Street",
}

LINES = [
    {"name": "Tiling", "unit": "m2", "quantity": 15, "subtotal": Decimal("1845")},
    {"name": "Paint", "unit": "litre", "quantity": 3, "subtotal": Decimal("59.97")},
]

TOTAL = Decimal("1904.97")

INTERNAL_QUOTE = {
    "customer": CUSTOMER,
    "lines": [
        {
            "name": "Tiling",
            "unit": "m2",
            "quantity": 15,
            "subtotal": Decimal("1845"),
            "unit_cost": Decimal("80"),
            "margin": Decimal("0.35"),
        }
    ],
    "total": Decimal("1845"),
    "internal_notes": "do not show",
}


def test_build_quote_returns_dict():
    quote = build_quote(CUSTOMER, LINES, TOTAL)
    assert isinstance(quote, dict)
    assert quote == {"customer": CUSTOMER, "lines": LINES, "total": TOTAL}


def test_build_quote_keeps_customer_lines_and_total():
    quote = build_quote(CUSTOMER, LINES, TOTAL)
    assert quote["customer"]["name"] == "Jane Doe"
    assert quote["lines"][1]["name"] == "Paint"
    assert quote["total"] == Decimal("1904.97")


def test_build_quote_allows_empty_lines():
    quote = build_quote(CUSTOMER, [], Decimal("0"))
    assert quote["lines"] == []
    assert quote["total"] == Decimal("0")


def test_customer_view_has_same_content():
    quote = build_quote(CUSTOMER, LINES, TOTAL)
    assert customer_view(quote) == quote


def test_customer_view_returns_new_objects():
    quote = build_quote(CUSTOMER, LINES, TOTAL)
    view = customer_view(quote)
    assert view is not quote
    assert view["lines"] is not quote["lines"]


def test_customer_view_hides_internal_line_fields():
    public = customer_view(INTERNAL_QUOTE)
    assert "unit_cost" not in public["lines"][0]
    assert "margin" not in public["lines"][0]


def test_customer_view_hides_internal_quote_fields():
    public = customer_view(INTERNAL_QUOTE)
    assert "internal_notes" not in public


def test_customer_view_keeps_only_public_line_fields():
    public = customer_view(INTERNAL_QUOTE)
    assert public == {
        "customer": CUSTOMER,
        "lines": [
            {
                "name": "Tiling",
                "unit": "m2",
                "quantity": 15,
                "subtotal": Decimal("1845"),
            }
        ],
        "total": Decimal("1845"),
    }
