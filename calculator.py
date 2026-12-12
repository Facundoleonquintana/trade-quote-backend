from decimal import Decimal


def calculate_line(item, quantity):
    """Calcula una línea de presupuesto a partir de un ítem y una cantidad."""
    unit_price = Decimal(str(item["unit_price"]))
    qty = Decimal(str(quantity))

    if qty < 0:
        raise ValueError("quantity cannot be negative")
    if unit_price < 0:
        raise ValueError("unit_price cannot be negative")

    subtotal = unit_price * qty
    return {
        "name": item["name"],
        "unit": item["unit"],
        "quantity": quantity,
        "subtotal": subtotal,
    }


def calculate_total(lines):
    """Suma los subtotales de todas las líneas y devuelve el total."""
    total = Decimal("0")
    for line in lines:
        total += line["subtotal"]
    return total
