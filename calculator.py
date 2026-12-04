from decimal import Decimal

def calculate_line(item, quantity):
    """Calcula una línea de presupuesto a partir de un ítem y una cantidad."""
    
    unit_price = Decimal(str(item["unit_price"])) 
    qty = Decimal(str(quantity))
  

    # 1) validar quantity
    if qty < 0 : raise ValueError ("quantity cannot be negative")
    # 2) validar item["unit_price"]
    if unit_price <0 : raise ValueError("unit_price cannot be negative")
    # 3) convertir a Decimal y calcular subtotal
    subtotal = unit_price * qty
    # 4) devolver el diccionario de la línea 
    return {
        "name": item["name"],
        "unit": item["unit"],
        "quantity": quantity,
        "subtotal": subtotal,
    }


# ---- calculate_line ----
item = {"name": "Tiling", "unit_price": 123, "unit": "m2"}
line = calculate_line(item, 15)
assert line == {
    "name": "Tiling",
    "unit": "m2",
    "quantity": 15,
    "subtotal": Decimal("1845"),
}

assert calculate_line(item, 0)["subtotal"] == Decimal("0")

paint = {"name": "Paint", "unit_price": "19.99", "unit": "litre"}
assert calculate_line(paint, 3)["subtotal"] == Decimal("59.97")

try:
    calculate_line(item, -1)
    assert False, "should have raised ValueError"
except ValueError:
    pass

try:
    calculate_line({"name": "Bad", "unit_price": -5, "unit": "m2"}, 2)
    assert False, "should have raised ValueError"
except ValueError:
    pass

print("Calculate line checks passed")