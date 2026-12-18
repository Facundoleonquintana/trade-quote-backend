import pytest
from fastapi.testclient import TestClient

from api import app
from storage import load_json, save_json


@pytest.fixture
def client(tmp_path):
    """Aísla cada test: la API usa archivos temporales para precios y clientes."""
    original_prices_path = app.state.prices_path
    original_customers_path = app.state.customers_path
    app.state.prices_path = tmp_path / "prices.json"
    app.state.customers_path = tmp_path / "customers.json"
    with TestClient(app) as test_client:
        yield test_client
    app.state.prices_path = original_prices_path
    app.state.customers_path = original_customers_path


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
    save_json(items, app.state.prices_path)

    response = client.get("/prices")
    assert response.status_code == 200
    assert response.json() == items


def test_get_price_by_name(client):
    items = [
        {"name": "Tiling", "unit_price": 123, "unit": "m2"},
        {"name": "Paint", "unit_price": 19.99, "unit": "litre"},
    ]
    save_json(items, app.state.prices_path)

    response = client.get("/prices/Tiling")
    assert response.status_code == 200
    assert response.json() == items[0]


def test_get_price_by_name_missing_returns_404(client):
    save_json([], app.state.prices_path)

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
    assert load_json(app.state.prices_path) == [payload]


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
