
def create_price_item(name, unit_price, unit):
    """Crea un ítem base para la librería."""
    return {
        "name": name,
        "unit_price": unit_price,
        "unit": unit,
    }


def add_item(items, item):
    """Guarda un ítem dentro de la lista de la librería."""
    items.append(item)
    return items


def quote_line_total(item, quantity):
    """Toma un ítem ya guardado y calcula su subtotal según la cantidad."""
    return item["unit_price"] * quantity

def find_item_by_name(items, name):
    """Devuelve el ítem cuyo nombre coincide, o None si no existe."""
    for item in items:
        if item["name"] == name:
            return item
    return None


# ---- create_price_item ----
item = create_price_item("Tiling", 123, "m2")
assert isinstance(item, dict)
assert item == {"name": "Tiling", "unit_price": 123, "unit": "m2"}
assert create_price_item("Concreting", 250, "m2")["unit_price"] == 250
print("All checks passed")

# ---- add_item ----
library = []
library = add_item(library, create_price_item("Tiling", 123, "m2"))
assert len(library) == 1
assert library[0]["name"] == "Tiling"

library = add_item(library, create_price_item("Concreting", 250, "m2"))
assert len(library) == 2
assert library[0]["name"] == "Tiling"
assert library[1]["name"] == "Concreting"
print("Stage 1 checks passed")

# ---- quote_line_total ----
tiling = create_price_item("Tiling", 123, "m2")
assert quote_line_total(tiling, 15) == 1845
assert quote_line_total(tiling, 0) == 0
assert quote_line_total(create_price_item("Concreting", 250, "m2"), 2) == 500
print("Calculator checks passed")

# ---- find_item_by_name ----
found = find_item_by_name(library, "Tiling")
assert found == {"name": "Tiling", "unit_price": 123, "unit": "m2"}

found = find_item_by_name(library, "Concreting")
assert found["unit_price"] == 250

assert find_item_by_name(library, "Roofing") is None
print("Find checks passed")

     

