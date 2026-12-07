from decimal import Decimal
from pathlib import Path

from fpdf import FPDF


def export_quote_pdf(customer_view, path):
    """Genera el PDF de la vista pública y devuelve la ruta del archivo."""
    pdf = FPDF()
    pdf.add_page()

    pdf.set_font("Helvetica", size=16)
    pdf.cell(0, 10, "Quote", new_x="LMARGIN", new_y="NEXT")

    customer = customer_view["customer"]
    pdf.set_font("Helvetica", size=11)
    pdf.cell(0, 6, f"Customer: {customer['name']}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 6, f"Phone: {customer['phone']}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 6, f"Email: {customer['email']}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 6, f"Address: {customer['address']}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    pdf.set_font("Helvetica", style="B", size=11)
    pdf.cell(80, 8, "Item", border=1)
    pdf.cell(25, 8, "Unit", border=1)
    pdf.cell(25, 8, "Qty", border=1, align="R")
    pdf.cell(40, 8, "Subtotal", border=1, align="R", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", size=11)
    for line in customer_view["lines"]:
        pdf.cell(80, 8, str(line["name"]), border=1)
        pdf.cell(25, 8, str(line["unit"]), border=1)
        pdf.cell(25, 8, str(line["quantity"]), border=1, align="R")
        pdf.cell(
            40,
            8,
            f"{line['subtotal']:.2f}",
            border=1,
            align="R",
            new_x="LMARGIN",
            new_y="NEXT",
        )

    pdf.set_font("Helvetica", style="B", size=12)
    pdf.cell(
        0,
        10,
        f"Total: {customer_view['total']:.2f}",
        align="R",
        new_x="LMARGIN",
        new_y="NEXT",
    )

    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(output_path)
    return str(output_path)



# ---- export_quote_pdf ----
sample = {
    "customer": {
        "name": "Jane Doe",
        "phone": "555-0100",
        "email": "jane@example.com",
        "address": "123 Main Street",
    },
    "lines": [
        {"name": "Tiling", "unit": "m2", "quantity": 15, "subtotal": Decimal("1845")},
        {"name": "Paint", "unit": "litre", "quantity": 3, "subtotal": Decimal("59.97")},
    ],
    "total": Decimal("1904.97"),
}

test_path = Path("output/test_quote.pdf")
if test_path.exists():
    test_path.unlink()

result = export_quote_pdf(sample, test_path)
assert Path(result) == test_path
assert test_path.exists()
assert test_path.stat().st_size > 0
assert test_path.read_bytes()[:4] == b"%PDF"
print("Export PDF checks passed")


