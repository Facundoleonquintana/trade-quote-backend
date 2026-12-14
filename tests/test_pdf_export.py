from decimal import Decimal

from pdf_export import export_quote_pdf


SAMPLE = {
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

EMPTY_SAMPLE = {
    "customer": SAMPLE["customer"],
    "lines": [],
    "total": Decimal("0"),
}


def test_export_quote_pdf_returns_path_string(tmp_path):
    pdf_path = tmp_path / "quote.pdf"
    result = export_quote_pdf(SAMPLE, pdf_path)
    assert result == str(pdf_path)


def test_export_quote_pdf_creates_file(tmp_path):
    pdf_path = tmp_path / "quote.pdf"
    export_quote_pdf(SAMPLE, pdf_path)
    assert pdf_path.exists()
    assert pdf_path.stat().st_size > 0


def test_export_quote_pdf_writes_pdf_header(tmp_path):
    pdf_path = tmp_path / "quote.pdf"
    export_quote_pdf(SAMPLE, pdf_path)
    assert pdf_path.read_bytes()[:4] == b"%PDF"


def test_export_quote_pdf_creates_parent_directories(tmp_path):
    pdf_path = tmp_path / "nested" / "quote.pdf"
    export_quote_pdf(SAMPLE, pdf_path)
    assert pdf_path.exists()


def test_export_quote_pdf_handles_empty_lines(tmp_path):
    pdf_path = tmp_path / "empty.pdf"
    export_quote_pdf(EMPTY_SAMPLE, pdf_path)
    assert pdf_path.exists()
    assert pdf_path.read_bytes()[:4] == b"%PDF"
