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


def customer_view(quote):
    """Devuelve una copia pública del presupuesto, sin datos internos."""
    public_lines = []
    for line in quote["lines"]:
        # agregá un dict con name, unit, quantity y subtotal

        public_lines.append({
            "name": line["name"],
            "unit": line["unit"],
            "quantity": line["quantity"],
            "subtotal": line["subtotal"],
        })
    return {
        "customer": quote["customer"],
        "lines": public_lines,
        "total": quote["total"],
    }

    # ---- customer_view ----
view = customer_view(quote)
assert view == quote
assert view is not quote
assert view["lines"] is not quote["lines"]

# el presupuesto interno puede tener campos que el cliente no debe ver
internal_quote = {
    "customer": customer,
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
public = customer_view(internal_quote)
assert public == {
    "customer": customer,
    "lines": [
        {"name": "Tiling", "unit": "m2", "quantity": 15, "subtotal": Decimal("1845")}
    ],
    "total": Decimal("1845"),
}
assert "unit_cost" not in public["lines"][0]
assert "margin" not in public["lines"][0]
assert "internal_notes" not in public
print("Customer view checks passed")
