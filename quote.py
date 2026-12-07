from decimal import Decimal


def build_quote(customer, lines, total):
    """Combina cliente, líneas y total en un diccionario de presupuesto."""
    # devolvé un dict con las claves "customer", "lines" y "total"
    return {
        "customer": customer,
        "lines": lines,
        "total": total,
    }



# ---- build_quote ----
customer = {
    "name": "Jane Doe",
    "phone": "555-0100",
    "email": "jane@example.com",
    "address": "123 Main Street",
}
lines = [
    {"name": "Tiling", "unit": "m2", "quantity": 15, "subtotal": Decimal("1845")},
    {"name": "Paint", "unit": "litre", "quantity": 3, "subtotal": Decimal("59.97")},
]
total = Decimal("1904.97")

quote = build_quote(customer, lines, total)
assert isinstance(quote, dict)
assert quote == {"customer": customer, "lines": lines, "total": total}
assert quote["customer"]["name"] == "Jane Doe"
assert quote["lines"][1]["name"] == "Paint"
assert quote["total"] == Decimal("1904.97")

# presupuesto sin líneas
empty = build_quote(customer, [], Decimal("0"))
assert empty["lines"] == []
assert empty["total"] == Decimal("0")

print("Build quote checks passed")