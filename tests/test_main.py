from main import main


def test_main_generates_pdf(tmp_path):
    pdf_path = tmp_path / "quote.pdf"
    result = main(pdf_path)
    assert result == str(pdf_path)
    assert pdf_path.exists()
    assert pdf_path.read_bytes()[:4] == b"%PDF"
