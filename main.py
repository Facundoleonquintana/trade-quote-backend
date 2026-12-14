from calculator import calculate_line, calculate_total
from customers import create_customer
from pdf_export import export_quote_pdf
from price_library import create_price_item
from quote import build_quote, customer_view


def main(output_path="output/quote.pdf"):
    """Run the complete quote flow and export a sample PDF."""
    tiling = create_price_item("Tiling", 123, "m2")
    paint = create_price_item("Paint", "19.99", "litre")

    customer = create_customer(
        "Jane Doe",
        "555-0100",
        "jane@example.com",
        "123 Main Street",
    )

    lines = [
        calculate_line(tiling, 15),
        calculate_line(paint, 3),
    ]
    total = calculate_total(lines)

    quote = build_quote(customer, lines, total)
    view = customer_view(quote)
    pdf_path = export_quote_pdf(view, output_path)

    print(f"Quote for {customer['name']}")
    print(f"Lines: {len(lines)}")
    print(f"Total: {total:.2f}")
    print(f"PDF: {pdf_path}")

    return pdf_path


if __name__ == "__main__":
    main()
