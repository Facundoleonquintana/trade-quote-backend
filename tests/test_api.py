import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api import (
    _configured_db_path,
    _configured_pdf_output_dir,
    _is_production,
    app,
)
from database import (
    get_connection,
    get_quote,
    init_db,
    insert_customer,
    insert_price,
    insert_quote,
    list_customers,
    list_prices,
    list_quotes,
)
from auth import create_user as db_create_user
from tokens import create_token, verify_token


@pytest.fixture
def client(tmp_path):
    """Aisla cada test: DB SQLite temporal, PDF temporales y token de pruebas."""
    original_pdf_output_dir = app.state.pdf_output_dir
    original_db_path = app.state.db_path
    original_auth_secret = app.state.auth_secret
    app.state.pdf_output_dir = tmp_path / "pdf"
    app.state.db_path = tmp_path / "app.db"
    init_db(app.state.db_path)
    with TestClient(app) as test_client:
        db_create_user(app.state.db_path, "api.tester", "secret123")
        token = create_token("api.tester", app.state.auth_secret)
        test_client.headers["Authorization"] = f"Bearer {token}"
        yield test_client
    app.state.pdf_output_dir = original_pdf_output_dir
    app.state.db_path = original_db_path
    app.state.auth_secret = original_auth_secret


def test_health_returns_ok(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_post_auth_register_creates_user(client):
    response = client.post(
        "/auth/register",
        json={"username": "  Jane.Doe ", "password": "secret123"},
    )

    assert response.status_code == 201
    assert response.json()["username"] == "jane.doe"
    assert "password_hash" not in response.json()
    with get_connection(app.state.db_path) as connection:
        row = connection.execute(
            "SELECT password_hash FROM users WHERE username = ?", ("jane.doe",)
        ).fetchone()
    assert row["password_hash"] != "secret123"


def test_post_auth_register_rejects_duplicate(client):
    payload = {"username": "Jane.Doe", "password": "secret123"}
    assert client.post("/auth/register", json=payload).status_code == 201

    response = client.post(
        "/auth/register", json={**payload, "username": " jane.doe ", "password": "other"}
    )

    assert response.status_code == 409
    assert response.json() == {"detail": "username already exists"}


def test_post_auth_register_rejects_empty_fields(client):
    response = client.post("/auth/register", json={"username": "   ", "password": "secret123"})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] == "username"


def test_post_auth_login_returns_signed_bearer_token(client):
    assert client.post(
        "/auth/register", json={"username": "Jane.Doe", "password": "secret123"}
    ).status_code == 201

    response = client.post(
        "/auth/login", json={"username": " JANE.DOE ", "password": "secret123"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert verify_token(body["access_token"], app.state.auth_secret) == "jane.doe"


def test_post_auth_login_rejects_wrong_password(client):
    client.post("/auth/register", json={"username": "Jane.Doe", "password": "secret123"})

    response = client.post(
        "/auth/login", json={"username": "Jane.Doe", "password": "wrong"}
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "invalid credentials"}


def test_post_auth_login_rejects_unknown_user(client):
    response = client.post(
        "/auth/login", json={"username": "Unknown", "password": "secret123"}
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "invalid credentials"}


def test_write_endpoints_require_bearer_token(client):
    client.headers.pop("Authorization")
    payloads = [
        ("/prices", {"name": "Tiling", "unit_price": 123, "unit": "m2"}),
        ("/customers", {"name": "Jane Doe", "phone": "1", "email": "j@e.com", "address": "Main"}),
        ("/quotes", {"customer_name": "Jane Doe", "items": [{"name": "Tiling", "quantity": 1}]}),
    ]

    for path, payload in payloads:
        response = client.post(path, json=payload)

        assert response.status_code == 401
        assert response.json() == {"detail": "not authenticated"}
        assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize(
    "header,detail",
    [
        ("Basic dXNlcjpwYXNz", "not authenticated"),
        ("Bearer", "not authenticated"),
        ("Bearer bad.token", "invalid token"),
        (
            f"Bearer {create_token('api.tester', 'wrong-secret', ttl_seconds=-1)}",
            "invalid token",
        ),
        ("EXPIRED", "token expired"),
    ],
)
def test_write_endpoints_reject_invalid_authorization(client, header, detail):
    if header == "EXPIRED":
        header = f"Bearer {create_token('api.tester', app.state.auth_secret, ttl_seconds=-1)}"
    client.headers["Authorization"] = header

    response = client.post(
        "/prices", json={"name": "Tiling", "unit_price": 123, "unit": "m2"}
    )

    assert response.status_code == 401
    assert response.json() == {"detail": detail}
    assert response.headers["www-authenticate"] == "Bearer"


def test_bearer_scheme_is_case_insensitive_and_tolerates_extra_spaces(client):
    client.headers["Authorization"] = f"  bEaReR   {create_token('api.tester', app.state.auth_secret)}  "

    response = client.post(
        "/prices", json={"name": "Tiling", "unit_price": 123, "unit": "m2"}
    )

    assert response.status_code == 201


def test_get_endpoints_remain_public_without_token(client):
    client.headers.pop("Authorization")
    insert_price(app.state.db_path, {"name": "Tiling", "unit_price": 123, "unit": "m2"})

    assert client.get("/health").status_code == 200
    assert client.get("/prices").status_code == 200
    assert client.get("/prices/Tiling").status_code == 200
    assert client.get("/customers").status_code == 200
    assert client.get("/quotes").status_code == 200


def test_auth_endpoints_remain_public_without_token(client):
    client.headers.pop("Authorization")

    register = client.post(
        "/auth/register", json={"username": "new.user", "password": "secret123"}
    )
    login = client.post(
        "/auth/login", json={"username": "new.user", "password": "secret123"}
    )

    assert register.status_code == 201
    assert login.status_code == 200
    assert "access_token" in login.json()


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


def test_post_price_maps_db_integrity_error_to_409(client, monkeypatch):
    """Si la DB rechaza la unicidad, la API responde 409 con el mismo detail."""

    def _raise_integrity_error(*_args, **_kwargs):
        raise sqlite3.IntegrityError("UNIQUE constraint failed: prices.name_key")

    monkeypatch.setattr("api.db_insert_price", _raise_integrity_error)

    response = client.post(
        "/prices",
        json={"name": "Tiling", "unit_price": 123, "unit": "m2"},
    )

    assert response.status_code == 409
    assert response.json() == {"detail": "price item already exists"}


def test_post_price_does_not_mask_other_integrity_errors(client, monkeypatch):
    """Un NOT NULL o FK futuro no debe enmascararse como 409."""

    def _raise_not_null(*_args, **_kwargs):
        raise sqlite3.IntegrityError("NOT NULL constraint failed: prices.name")

    monkeypatch.setattr("api.db_insert_price", _raise_not_null)

    with pytest.raises(sqlite3.IntegrityError, match="NOT NULL"):
        client.post("/prices", json={"name": "Tiling", "unit_price": 123, "unit": "m2"})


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
    for customer in customers:
        insert_customer(app.state.db_path, customer)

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
    insert_customer(app.state.db_path, customers[0])

    response = client.get("/customers/Jane%20Doe")
    assert response.status_code == 200
    assert response.json() == customers[0]


def test_get_customer_by_name_missing_returns_404(client):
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
    assert list_customers(app.state.db_path) == [payload]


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


def test_post_customer_maps_db_integrity_error_to_409(client, monkeypatch):
    """Si la DB rechaza la unicidad, la API responde 409 con el mismo detail."""

    def _raise_integrity_error(*_args, **_kwargs):
        raise sqlite3.IntegrityError("UNIQUE constraint failed: customers.name_key")

    monkeypatch.setattr("api.db_insert_customer", _raise_integrity_error)

    response = client.post(
        "/customers",
        json={
            "name": "Jane Doe",
            "phone": "555-0100",
            "email": "jane@example.com",
            "address": "123 Main Street",
        },
    )

    assert response.status_code == 409
    assert response.json() == {"detail": "customer already exists"}


def test_post_customer_does_not_mask_other_integrity_errors(client, monkeypatch):
    """Un NOT NULL o FK futuro no debe enmascararse como 409."""

    def _raise_not_null(*_args, **_kwargs):
        raise sqlite3.IntegrityError("NOT NULL constraint failed: customers.name")

    monkeypatch.setattr("api.db_insert_customer", _raise_not_null)

    with pytest.raises(sqlite3.IntegrityError, match="NOT NULL"):
        client.post(
            "/customers",
            json={
                "name": "Jane Doe",
                "phone": "555-0100",
                "email": "jane@example.com",
                "address": "123 Main Street",
            },
        )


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
    insert_customer(app.state.db_path, customer)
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
    saved = list_quotes(app.state.db_path)

    assert len(saved) == 1
    assert saved[0]["total"] == "1845"
    assert saved[0]["lines"][0]["subtotal"] == "1845"


def test_post_quote_missing_customer_returns_404(client):
    insert_price(app.state.db_path, {"name": "Tiling", "unit_price": 123, "unit": "m2"})

    response = client.post(
        "/quotes",
        json={"customer_name": "Unknown", "items": [{"name": "Tiling", "quantity": 1}]},
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "customer not found"}


def test_post_quote_missing_price_item_returns_404(client):
    insert_customer(
        app.state.db_path,
        {"name": "Jane Doe", "phone": "555-0100", "email": "j@e.com", "address": "Main"},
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
    insert_quote(app.state.db_path, saved_quote)

    response = client.get("/quotes/1/pdf")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/pdf")
    assert response.content.startswith(b"%PDF")


def test_get_quote_pdf_missing_returns_404(client):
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
    insert_quote(app.state.db_path, saved_quote)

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
    assert "authRequest(" in js_response.text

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
    assert 'id="quote-filter-form"' in response.text
    assert 'id="quote-filter-customer"' in response.text
    assert 'id="quote-filter-clear"' in response.text
    assert "Saved quotes" in response.text
    assert 'colspan="6"' in response.text
    assert "<th>Created</th>" in response.text
    assert "<th>Created by</th>" in response.text


def test_ui_quotes_js_returns_200(client):
    response = client.get("/static/quotes.js")

    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"]
    assert "/quotes/history" in response.text
    assert "buildQuotesHistoryPath" in response.text
    assert "quoteFilterCustomer" in response.text
    assert "quoteFilterClear" in response.text
    assert "/quotes/${quoteNumber}/pdf" in response.text
    assert "getQuoteNumber" in response.text
    assert "handleUnauthorized(err)" in response.text
    assert "apiRequest(`/quotes/${encodeURIComponent(quoteNumber)}`)" in response.text


@pytest.mark.parametrize("page", ["/", "/static/prices.html", "/static/customers.html", "/static/quotes-new.html", "/static/quotes.html"])
def test_ui_pages_include_auth_bar_and_load_auth_js(client, page):
    response = client.get(page)

    assert response.status_code == 200
    assert 'id="auth-login-form"' in response.text
    assert 'id="auth-status"' in response.text
    assert 'id="auth-logout"' in response.text
    assert '<script src="/static/auth.js"></script>' in response.text


def test_ui_auth_js_serves_shared_token_helper(client):
    response = client.get("/static/auth.js")

    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"]
    assert "sessionStorage" in response.text
    assert "Bearer" in response.text
    assert "401" in response.text
    auth_request_body = response.text.split("async function authRequest")[1].split("function showAuthMessage")[0]
    assert "...(options.headers || {})" in auth_request_body
    assert '"Content-Type"' not in auth_request_body


@pytest.mark.parametrize("script", ["app.js", "prices.js", "customers.js", "quotes-new.js", "quotes.js"])
def test_ui_scripts_use_auth_request_without_direct_fetch(client, script):
    response = client.get(f"/static/{script}")

    assert response.status_code == 200
    assert "authRequest(" in response.text
    assert "fetch(" not in response.text
    assert "error.status = response.status" in response.text


@pytest.mark.parametrize("script", ["prices.js", "customers.js", "quotes-new.js"])
def test_ui_write_forms_handle_unauthorized_without_reset(client, script):
    response = client.get(f"/static/{script}")

    assert response.status_code == 200
    assert "handleUnauthorized(err)" in response.text


def _seed_history(client):
    """Inserta tres presupuestos con fechas y clientes distintos."""
    for index, (name, created_at) in enumerate(
        [
            ("Jane Doe", "2026-12-20T08:00:00Z"),
            ("John Smith", "2026-12-24T09:30:00Z"),
            ("Janet Doe", "2026-12-24T11:00:00Z"),
        ],
        start=1,
    ):
        insert_quote(
            app.state.db_path,
            {
                "customer": {
                    "name": name,
                    "phone": "1",
                    "email": "j@e.com",
                    "address": "Main",
                },
                "lines": [{"name": "Tiling", "unit": "m2", "quantity": index, "subtotal": str(index * 10)}],
                "total": str(index * 10),
            },
            created_at=created_at,
            created_by="api.tester",
        )


def test_get_quote_history_returns_newest_first_with_metadata(client):
    _seed_history(client)

    response = client.get("/quotes/history")

    assert response.status_code == 200
    assert response.json() == [
        {
            "quote_number": 3,
            "customer_name": "Janet Doe",
            "total": "30",
            "created_at": "2026-12-24T11:00:00Z",
            "created_by": "api.tester",
        },
        {
            "quote_number": 2,
            "customer_name": "John Smith",
            "total": "20",
            "created_at": "2026-12-24T09:30:00Z",
            "created_by": "api.tester",
        },
        {
            "quote_number": 1,
            "customer_name": "Jane Doe",
            "total": "10",
            "created_at": "2026-12-20T08:00:00Z",
            "created_by": "api.tester",
        },
    ]


def test_get_quote_history_filters_and_paginates(client):
    _seed_history(client)

    filtered = client.get("/quotes/history", params={"customer": " doe ", "limit": 1, "offset": 1})

    assert filtered.status_code == 200
    assert [entry["quote_number"] for entry in filtered.json()] == [1]


@pytest.mark.parametrize(
    "params",
    [{"limit": 0}, {"limit": 201}, {"offset": -1}, {"limit": "abc"}],
)
def test_get_quote_history_rejects_invalid_pagination(client, params):
    response = client.get("/quotes/history", params=params)

    assert response.status_code == 422


def test_post_quote_records_authenticated_user(client):
    _seed_customer_and_prices(client)

    response = client.post(
        "/quotes",
        json={"customer_name": "Jane Doe", "items": [{"name": "Tiling", "quantity": 1}]},
    )

    assert response.status_code == 201
    history = client.get("/quotes/history").json()
    assert len(history) == 1
    assert history[0]["created_by"] == "api.tester"
    assert history[0]["created_at"].endswith("Z")


def test_is_production_only_for_explicit_app_env(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    assert _is_production() is True

    monkeypatch.setenv("APP_ENV", " PRODUCTION ")
    assert _is_production() is True

    monkeypatch.setenv("APP_ENV", "development")
    assert _is_production() is False

    monkeypatch.delenv("APP_ENV", raising=False)
    assert _is_production() is False


def test_render_like_env_does_not_trigger_production_mode(monkeypatch):
    # Render puede exponer variables propias; la regla sigue siendo APP_ENV explicito.
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.setenv("RENDER_SERVICE_ID", "srv-123")
    monkeypatch.setenv("PORT", "10000")

    assert _is_production() is False


def test_config_paths_default_when_env_missing(monkeypatch):
    monkeypatch.delenv("DATABASE_PATH", raising=False)
    monkeypatch.delenv("PDF_OUTPUT_DIR", raising=False)

    assert _configured_db_path() == Path("data/app.db")
    assert _configured_pdf_output_dir() == Path("output/quotes")


def test_config_paths_read_from_env(monkeypatch, tmp_path):
    db_path = tmp_path / "nested" / "data" / "app.db"
    pdf_dir = tmp_path / "nested" / "output" / "quotes"
    monkeypatch.setenv("DATABASE_PATH", str(db_path))
    monkeypatch.setenv("PDF_OUTPUT_DIR", str(pdf_dir))

    assert _configured_db_path() == db_path
    assert _configured_pdf_output_dir() == pdf_dir


def test_lifespan_requires_secret_in_production(monkeypatch, tmp_path):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("TRADE_QUOTE_SECRET", raising=False)
    original_db = app.state.db_path
    original_pdf = app.state.pdf_output_dir
    original_secret = app.state.auth_secret
    app.state.db_path = tmp_path / "app.db"
    app.state.pdf_output_dir = tmp_path / "pdf"
    app.state.auth_secret = None
    try:
        with pytest.raises(
            RuntimeError, match="TRADE_QUOTE_SECRET is required when APP_ENV=production"
        ):
            with TestClient(app):
                pass
    finally:
        app.state.db_path = original_db
        app.state.pdf_output_dir = original_pdf
        app.state.auth_secret = original_secret


def test_lifespan_accepts_configured_secret_in_production(monkeypatch, tmp_path):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("TRADE_QUOTE_SECRET", "prod-secret")
    original_db = app.state.db_path
    original_pdf = app.state.pdf_output_dir
    original_secret = app.state.auth_secret
    app.state.db_path = tmp_path / "app.db"
    app.state.pdf_output_dir = tmp_path / "pdf"
    app.state.auth_secret = None
    try:
        with TestClient(app) as test_client:
            assert app.state.auth_secret == "prod-secret"
            response = test_client.get("/health")
        assert response.status_code == 200
    finally:
        app.state.db_path = original_db
        app.state.pdf_output_dir = original_pdf
        app.state.auth_secret = original_secret


def test_lifespan_uses_ephemeral_secret_outside_production(monkeypatch, tmp_path):
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.delenv("TRADE_QUOTE_SECRET", raising=False)
    monkeypatch.setenv("RENDER", "true")  # no debe forzar modo produccion
    original_db = app.state.db_path
    original_pdf = app.state.pdf_output_dir
    original_secret = app.state.auth_secret
    app.state.db_path = tmp_path / "app.db"
    app.state.pdf_output_dir = tmp_path / "pdf"
    app.state.auth_secret = None
    try:
        with TestClient(app) as test_client:
            assert app.state.auth_secret
            assert len(app.state.auth_secret) >= 32
            assert test_client.get("/health").status_code == 200
    finally:
        app.state.db_path = original_db
        app.state.pdf_output_dir = original_pdf
        app.state.auth_secret = original_secret


def test_lifespan_creates_configured_directories(monkeypatch, tmp_path):
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.delenv("TRADE_QUOTE_SECRET", raising=False)
    db_path = tmp_path / "nested" / "data" / "app.db"
    pdf_dir = tmp_path / "nested" / "output" / "quotes"
    original_db = app.state.db_path
    original_pdf = app.state.pdf_output_dir
    original_secret = app.state.auth_secret
    app.state.db_path = db_path
    app.state.pdf_output_dir = pdf_dir
    app.state.auth_secret = None
    try:
        with TestClient(app):
            assert db_path.parent.exists()
            assert db_path.exists()
            assert pdf_dir.exists()
    finally:
        app.state.db_path = original_db
        app.state.pdf_output_dir = original_pdf
        app.state.auth_secret = original_secret


def test_get_quote_detail_returns_full_quote_with_metadata(client):
    _seed_history(client)

    response = client.get("/quotes/2")

    assert response.status_code == 200
    assert response.json() == {
        "customer": {
            "name": "John Smith",
            "phone": "1",
            "email": "j@e.com",
            "address": "Main",
        },
        "lines": [{"name": "Tiling", "unit": "m2", "quantity": 2, "subtotal": "20"}],
        "total": "20",
        "quote_number": 2,
        "created_at": "2026-12-24T09:30:00Z",
        "created_by": "api.tester",
    }
    # El endpoint de PDF sigue funcionando para el mismo numero.
    assert client.get("/quotes/2/pdf").status_code == 200


@pytest.mark.parametrize("number", [0, 99])
def test_get_quote_detail_returns_404_for_missing(client, number):
    response = client.get(f"/quotes/{number}")

    assert response.status_code == 404
    assert response.json() == {"detail": "quote not found"}

