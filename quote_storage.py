from decimal import Decimal

from storage import load_json, save_json

# Claves del presupuesto que contienen importes de dinero.
QUOTE_MONEY_FIELDS = ("total",)

# Claves dentro de cada línea que contienen importes de dinero.
LINE_MONEY_FIELDS = ("subtotal", "unit_cost", "margin")


def _money_to_text(value):
    """Convierte un Decimal en texto para que JSON pueda guardarlo sin perder exactitud."""
    if isinstance(value, Decimal):
        return str(value)
    return value


def _prepare_for_storage(quote):
    """Devuelve una copia del presupuesto con los importes listos para JSON."""
    prepared = dict(quote)

    # El total del presupuesto
    if "total" in prepared:
        prepared["total"] = _money_to_text(prepared["total"])

    # Los campos de dinero dentro de cada línea
    prepared_lines = []
    for line in prepared.get("lines", []):
        prepared_line = dict(line)
        for field in LINE_MONEY_FIELDS:
            if field in prepared_line:
                prepared_line[field] = _money_to_text(prepared_line[field])
        prepared_lines.append(prepared_line)
    prepared["lines"] = prepared_lines

    return prepared


def save_quote(quote, path):
    """Guarda un presupuesto como JSON, convirtiendo los importes a texto."""
    prepared = _prepare_for_storage(quote)
    return save_json(prepared, path)


def _text_to_money(value):
    """Convierte un texto guardado en JSON de vuelta a Decimal."""
    if isinstance(value, str):
        return Decimal(value)
    return value


def _restore_from_storage(data):
    """Devuelve una copia del presupuesto con los importes restaurados a Decimal."""
    restored = dict(data)

    # El total del presupuesto
    if "total" in restored:
        restored["total"] = _text_to_money(restored["total"])

    # Los campos de dinero dentro de cada línea
    restored_lines = []
    for line in restored.get("lines", []):
        restored_line = dict(line)
        for field in LINE_MONEY_FIELDS:
            if field in restored_line:
                restored_line[field] = _text_to_money(restored_line[field])
        restored_lines.append(restored_line)
    restored["lines"] = restored_lines

    return restored


def load_quote(path):
    """Lee un presupuesto desde JSON y restaura los importes como Decimal."""
    data = load_json(path)
    return _restore_from_storage(data)
