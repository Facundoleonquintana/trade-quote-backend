import pytest
from fastapi.testclient import TestClient

from api import app
from database import init_db, insert_price, list_prices
from storage import load_json, save_json


@pytest.fixture
def client(tmp_path):
    """Aísla cada test: DB temporal para precios y archivos temporales para clientes/quotes."""
    original_prices_path = app.state.prices_path
    original_customers_path = app.state.customers_path
    original_quotes_path = app.state.quotes_path
    original_pdf_output_dir = app.state.pdf_output_dir
    original_db_path = app.state.db_path
    app.state.prices_path = tmp_path / "prices.json"
    app.state.customers_path = tmp_path / "customers.json"
    app.state.quotes_path = tmp_path / "quotes.json"
    app.state.pdf_output_dir = tmp_path / "pdf"
    app.state.db_path = tmp_path / "app.db"
    init_db(app.state.db_path)
    with TestClient(app) as test_client:
        yield test_client
    app.state.prices_path = original_prices_path
    app.state.customers_path = original_customers_path
    app.state.quotes_path = original_quotes_path
    app.state.pdf_output_dir = original_pdf_output_dir
    app.state.db_path = original_db_path


def test_health_returns_ok(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_get_prices_empty(client):
    response = client.get("/prices")

    assert response.status_code == 200
    assert response.json() == []


def test_get_prices_returns_saved_items(client):
    items = [
        {"name": "Tiling", "unit_price": 123, "unit": "m2"},
        {"name": "Paint", "unit_price": 19.99, "unit": "litre"},
    ]
    for item in items:
        insert_price(app.state.db_path, item)

    response = client.get("/prices")
    assert response.status_code == 200
    assert response.json() == items


def test_get_price_by_name(client):
    items = [
        {"name": "Tiling", "unit_price": 123, "unit": "m2"},
        {"name": "Paint", "unit_price": 19.99, "unit": "litre"},
    ]
    for item in items:
        insert_price(app.state.db_path, item)

    response = client.get("/prices/Tiling")
    assert response.status_code == 200
    assert response.json() == items[0]


def test_get_price_by_name_missing_returns_404(client):
    response = client.get("/prices/Unknown")
    assert response.status_code == 404
    assert response.json() == {"detail": "price item not found"}


def test_post_price_creates_item(client):
    payload = {"name": "Paint", "unit_price": 19.99, "unit": "litre"}

    response = client.post("/prices", json=payload)
    assert response.status_code == 201
    assert response.json() == payload


def test_post_price_persists_item(client):
    payload = {"name": "Tiling", "unit_price": 123.5, "unit": "m2"}

    client.post("/prices", json=payload)
    assert list_prices(app.state.db_path) == [payload]


def test_post_price_rejects_empty_name(client):
    response = client.post(
        "/prices",
        json={"name": "   ", "unit_price": 10, "unit": "m2"},
    )

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] == "name"


def test_post_price_rejects_non_positive_unit_price(client):
    response = client.post(
        "/prices",
        json={"name": "Tiling", "unit_price": 0, "unit": "m2"},
    )

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] == "unit_price"


def test_post_price_rejects_duplicate_name(client):
    payload = {"name": "Tiling", "unit_price": 123, "unit": "m2"}
    assert client.post("/prices", json=payload).status_code == 201

    response = client.post("/prices", json=payload)

    assert response.status_code == 409
    assert response.json() == {"detail": "price item already exists"}


def test_post_price_rejects_duplicate_name_case_insensitive(client):
    payload = {"name": "Paint", "unit_price": 19.99, "unit": "litre"}
    assert client.post("/prices", json=payload).status_code == 201

    response = client.post(
        "/prices",
        json={"name": " paint ", "unit_price": 25, "unit": "litre"},
    )

    assert response.status_code == 409
    assert response.json() == {"detail": "price item already exists"}


def test_get_customers_empty(client):
    response = client.get("/customers")

    assert response.status_code == 200
    assert response.json() == []


def test_get_customers_returns_saved_items(client):
    customers = [
        {
            "name": "Jane Doe",
            "phone": "555-0100",
            "email": "jane@example.com",
            "address": "123 Main Street",
        },
        {
            "name": "Bob Smith",
            "phone": "555-0200",
            "email": "bob@example.com",
            "address": "456 Oak Avenue",
        },
    ]
    save_json(customers, app.state.customers_path)

    response = client.get("/customers")
    assert response.status_code == 200
    assert response.json() == customers


def test_get_customer_by_name(client):
    customers = [
        {
            "name": "Jane Doe",
            "phone": "555-0100",
            "email": "jane@example.com",
            "address": "123 Main Street",
        },
    ]
    save_json(customers, app.state.customers_path)

    response = client.get("/customers/Jane%20Doe")
    assert response.status_code == 200
    assert response.json() == customers[0]


def test_get_customer_by_name_missing_returns_404(client):
    save_json([], app.state.customers_path)

    response = client.get("/customers/Unknown")
    assert response.status_code == 404
    assert response.json() == {"detail": "customer not found"}


def test_post_customer_creates_customer(client):
    payload = {
        "name": "Jane Doe",
        "phone": "555-0100",
        "email": "jane@example.com",
        "address": "123 Main Street",
    }

    response = client.post("/customers", json=payload)
    assert response.status_code == 201
    assert response.json() == payload


def test_post_customer_persists_customer(client):
    payload = {
        "name": "Jane Doe",
        "phone": "555-0100",
        "email": "jane@example.com",
        "address": "123 Main Street",
    }

    client.post("/customers", json=payload)
    assert load_json(app.state.customers_path) == [payload]


def test_post_customer_rejects_empty_field(client):
    response = client.post(
        "/customers",
        json={"name": "Jane Doe", "phone": " ", "email": "j@e.com", "address": "Main"},
    )

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] == "phone"


def test_post_customer_rejects_duplicate_name(client):
    payload = {
        "name": "Jane Doe",
        "phone": "555-0100",
        "email": "jane@example.com",
        "address": "123 Main Street",
    }
    assert client.post("/customers", json=payload).status_code == 201

    response = client.post("/customers", json={**payload, "phone": "999"})

    assert response.status_code == 409
    assert response.json() == {"detail": "customer already exists"}


def _seed_customer_and_prices(client):
    customer = {
        "name": "Jane Doe",
        "phone": "555-0100",
        "email": "jane@example.com",
        "address": "123 Main Street",
    }
    prices = [
        {"name": "Tiling", "unit_price": 123, "unit": "m2"},
        {"name": "Paint", "unit_price": 19.99, "unit": "litre"},
    ]
    save_json([customer], app.state.customers_path)
    for item in prices:
        insert_price(app.state.db_path, item)
    return customer, prices


def test_get_quotes_empty(client):
    response = client.get("/quotes")

    assert response.status_code == 200
    assert response.json() == []


def test_post_quote_creates_quote(client):
    customer, _ = _seed_customer_and_prices(client)
    payload = {
        "customer_name": "Jane Doe",
        "items": [
            {"name": "Tiling", "quantity": 15},
            {"name": "Paint", "quantity": 3},
        ],
    }

    response = client.post("/quotes", json=payload)

    assert response.status_code == 201
    body = response.json()
    assert body["customer"] == customer
    assert body["lines"] == [
        {"name": "Tiling", "unit": "m2", "quantity": 15, "subtotal": "1845"},
        {"name": "Paint", "unit": "litre", "quantity": 3, "subtotal": "59.97"},
    ]
    assert body["total"] == "1904.97"


def test_post_quote_persists_quote(client):
    _seed_customer_and_prices(client)
    payload = {
        "customer_name": "Jane Doe",
        "items": [{"name": "Tiling", "quantity": 15}],
    }

    client.post("/quotes", json=payload)
    saved = load_json(app.state.quotes_path)

    assert len(saved) == 1
    assert saved[0]["total"] == "1845"
    assert saved[0]["lines"][0]["subtotal"] == "1845"


def test_post_quote_missing_customer_returns_404(client):
    save_json([], app.state.customers_path)
    insert_price(app.state.db_path, {"name": "Tiling", "unit_price": 123, "unit": "m2"})

    response = client.post(
        "/quotes",
        json={"customer_name": "Unknown", "items": [{"name": "Tiling", "quantity": 1}]},
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "customer not found"}


def test_post_quote_missing_price_item_returns_404(client):
    save_json(
        [{"name": "Jane Doe", "phone": "555-0100", "email": "j@e.com", "address": "Main"}],
        app.state.customers_path,
    )

    response = client.post(
        "/quotes",
        json={"customer_name": "Jane Doe", "items": [{"name": "Tiling", "quantity": 1}]},
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "price item not found: Tiling"}


def test_post_quote_negative_quantity_returns_422(client):
    _seed_customer_and_prices(client)

    response = client.post(
        "/quotes",
        json={"customer_name": "Jane Doe", "items": [{"name": "Tiling", "quantity": -1}]},
    )

    assert response.status_code == 422
    body = response.json()
    assert body["detail"][0]["loc"][-1] == "quantity"


def test_post_quote_rejects_empty_items(client):
    _seed_customer_and_prices(client)

    response = client.post(
        "/quotes",
        json={"customer_name": "Jane Doe", "items": []},
    )

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] == "items"


def test_post_quote_rejects_zero_quantity(client):
    _seed_customer_and_prices(client)

    response = client.post(
        "/quotes",
        json={"customer_name": "Jane Doe", "items": [{"name": "Tiling", "quantity": 0}]},
    )

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] == "quantity"


def test_get_quote_pdf_returns_pdf(client):
    saved_quote = {
        "customer": {
            "name": "Jane Doe",
            "phone": "555-0100",
            "email": "jane@example.com",
            "address": "123 Main Street",
        },
        "lines": [
            {"name": "Tiling", "unit": "m2", "quantity": 15, "subtotal": "1845"},
        ],
        "total": "1845",
    }
    save_json([saved_quote], app.state.quotes_path)

    response = client.get("/quotes/1/pdf")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/pdf")
    assert response.content.startswith(b"%PDF")


def test_get_quote_pdf_missing_returns_404(client):
    save_json([], app.state.quotes_path)

    response = client.get("/quotes/1/pdf")
    assert response.status_code == 404
    assert response.json() == {"detail": "quote not found"}

    response_zero = client.get("/quotes/0/pdf")
    assert response_zero.status_code == 404
    assert response_zero.json() == {"detail": "quote not found"}


def test_get_quote_pdf_uses_public_view(client):
    saved_quote = {
        "customer": {
            "name": "Jane Doe",
            "phone": "555-0100",
            "email": "jane@example.com",
            "address": "123 Main Street",
        },
        "lines": [
            {
                "name": "Tiling",
                "unit": "m2",
                "quantity": 15,
                "subtotal": "1845",
                "unit_cost": "50",
                "margin": "0.2",
                "internal_notes": "secret",
            },
        ],
        "total": "1845",
    }
    save_json([saved_quote], app.state.quotes_path)

    response = client.get("/quotes/1/pdf")

    assert response.status_code == 200
    assert response.content.startswith(b"%PDF")
    # el endpoint generó el PDF desde la vista pública (smoke check de pipeline)
    assert (app.state.pdf_output_dir / "quote-1.pdf").exists()



def test_ui_index_returns_200_html(client):
    response = client.get("/")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "Trade Quote" in response.text
    assert 'id="health-status"' in response.text


def test_ui_static_assets_return_200(client):
    js_response = client.get("/static/app.js")
    css_response = client.get("/static/styles.css")

    assert js_response.status_code == 200
    assert "javascript" in js_response.headers["content-type"]
    assert "fetch(" in js_response.text

    assert css_response.status_code == 200
    assert "text/css" in css_response.headers["content-type"]


def test_ui_prices_page_returns_200_html(client):
    response = client.get("/static/prices.html")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert 'id="price-search-form"' in response.text
    assert "Price library" in response.text


def test_ui_prices_js_returns_200(client):
    response = client.get("/static/prices.js")

    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"]
    assert "encodeURIComponent(" in response.text


def test_ui_customers_page_returns_200_html(client):
    response = client.get("/static/customers.html")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert 'id="customer-search-form"' in response.text
    assert "Customer directory" in response.text


def test_ui_customers_js_returns_200(client):
    response = client.get("/static/customers.js")

    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"]
    assert "encodeURIComponent(" in response.text


def test_ui_new_quote_page_returns_200_html(client):
    response = client.get("/static/quotes-new.html")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert 'id="quote-form"' in response.text
    assert 'id="quote-lines"' in response.text
    assert "Create quote" in response.text


def test_ui_new_quote_js_returns_200(client):
    response = client.get("/static/quotes-new.js")

    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"]
    assert 'apiRequest("/quotes"' in response.text
    assert "customer_name" in response.text


def test_ui_quotes_page_returns_200_html(client):
    response = client.get("/static/quotes.html")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert 'id="quotes-body"' in response.text
    assert 'id="quote-pdf-link"' in response.text
    assert "Saved quotes" in response.text


def test_ui_quotes_js_returns_200(client):
    response = client.get("/static/quotes.js")

    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"]
    assert "/quotes/${quoteNumber}/pdf" in response.text
    assert "getQuoteNumber" in response.text

