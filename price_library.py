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
