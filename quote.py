def build_quote(customer, lines, total):
    """Combina cliente, líneas y total en un diccionario de presupuesto."""
    return {
        "customer": customer,
        "lines": lines,
        "total": total,
    }


def customer_view(quote):
    """Devuelve una copia pública del presupuesto, sin datos internos."""
    public_lines = []
    for line in quote["lines"]:
        public_lines.append(
            {
                "name": line["name"],
                "unit": line["unit"],
                "quantity": line["quantity"],
                "subtotal": line["subtotal"],
            }
        )
    return {
        "customer": quote["customer"],
        "lines": public_lines,
        "total": quote["total"],
    }
