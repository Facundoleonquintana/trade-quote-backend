import sqlite3

from database import get_connection, init_db, SCHEMA_VERSION


def _table_names(db_path):
    with get_connection(db_path) as connection:
        rows = connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
    return [row["name"] for row in rows]


def test_init_db_creates_file_and_tables(tmp_path):
    db_path = tmp_path / "app.db"

    result = init_db(db_path)

    assert result == str(db_path)
    assert db_path.exists()

    names = _table_names(db_path)
    assert "prices" in names
    assert "customers" in names
    assert "quotes" in names
    assert "quote_lines" in names


def test_init_db_is_idempotent(tmp_path):
    db_path = tmp_path / "app.db"

    init_db(db_path)
    init_db(db_path)

    names = _table_names(db_path)
    assert names.count("prices") == 1
    assert names.count("customers") == 1
    assert names.count("quotes") == 1
    assert names.count("quote_lines") == 1


def test_get_connection_enables_foreign_keys(tmp_path):
    db_path = tmp_path / "app.db"
    init_db(db_path)

    with get_connection(db_path) as connection:
        value = connection.execute("PRAGMA foreign_keys").fetchone()[0]

    assert value == 1


def test_insert_and_list_prices(tmp_path):
    db_path = tmp_path / "app.db"
    init_db(db_path)

    from database import insert_price, list_prices

    insert_price(db_path, {"name": "Tiling", "unit_price": 123, "unit": "m2"})
    insert_price(db_path, {"name": "Paint", "unit_price": 19.99, "unit": "litre"})

    assert list_prices(db_path) == [
        {"name": "Tiling", "unit_price": 123, "unit": "m2"},
        {"name": "Paint", "unit_price": 19.99, "unit": "litre"},
    ]


def test_find_price_by_name(tmp_path):
    db_path = tmp_path / "app.db"
    init_db(db_path)

    from database import insert_price, find_price_by_name

    insert_price(db_path, {"name": "Tiling", "unit_price": 123, "unit": "m2"})

    assert find_price_by_name(db_path, "Tiling") == {
        "name": "Tiling",
        "unit_price": 123,
        "unit": "m2",
    }
    assert find_price_by_name(db_path, "Unknown") is None

def test_insert_and_list_customers(tmp_path):
    db_path = tmp_path / "app.db"
    init_db(db_path)

    from database import insert_customer, list_customers

    jane = {
        "name": "Jane Doe",
        "phone": "555-0100",
        "email": "jane@example.com",
        "address": "123 Main Street",
    }
    bob = {
        "name": "Bob Smith",
        "phone": "555-0200",
        "email": "bob@example.com",
        "address": "456 Oak Avenue",
    }
    insert_customer(db_path, jane)
    insert_customer(db_path, bob)

    assert list_customers(db_path) == [jane, bob]


def test_find_customer_by_name(tmp_path):
    db_path = tmp_path / "app.db"
    init_db(db_path)

    from database import insert_customer, find_customer_by_name

    jane = {
        "name": "Jane Doe",
        "phone": "555-0100",
        "email": "jane@example.com",
        "address": "123 Main Street",
    }
    insert_customer(db_path, jane)

    assert find_customer_by_name(db_path, "Jane Doe") == jane
    assert find_customer_by_name(db_path, "Unknown") is None

def test_insert_and_list_quotes(tmp_path):
    db_path = tmp_path / "app.db"
    init_db(db_path)

    from database import insert_quote, list_quotes

    quote = {
        "customer": {
            "name": "Jane Doe",
            "phone": "555-0100",
            "email": "jane@example.com",
            "address": "123 Main Street",
        },
        "lines": [
            {"name": "Tiling", "unit": "m2", "quantity": 15, "subtotal": "1845"},
            {"name": "Paint", "unit": "litre", "quantity": 3, "subtotal": "59.97"},
        ],
        "total": "1904.97",
    }

    saved = insert_quote(db_path, quote)

    assert saved == quote
    assert list_quotes(db_path) == [quote]


def test_get_quote_by_number(tmp_path):
    db_path = tmp_path / "app.db"
    init_db(db_path)

    from database import get_quote, insert_quote

    quote = {
        "customer": {"name": "Jane Doe", "phone": "1", "email": "j@e.com", "address": "Main"},
        "lines": [{"name": "Tiling", "unit": "m2", "quantity": 1, "subtotal": "10"}],
        "total": "10",
    }
    insert_quote(db_path, quote)

    assert get_quote(db_path, 1) == quote
    assert get_quote(db_path, 2) is None


def test_init_db_sets_schema_version(tmp_path):
    db_path = tmp_path / "app.db"

    init_db(db_path)

    with get_connection(db_path) as connection:
        version = connection.execute("PRAGMA user_version").fetchone()[0]

    assert version == SCHEMA_VERSION


def test_init_db_migrates_existing_v0_db_without_losing_data(tmp_path):
    db_path = tmp_path / "app.db"

    # Simula una DB vieja (v0) con tablas existentes y datos.
    with get_connection(db_path) as connection:
        connection.execute(
            "CREATE TABLE prices (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, unit_price REAL NOT NULL, unit TEXT NOT NULL)"
        )
        connection.execute(
            "INSERT INTO prices (name, unit_price, unit) VALUES (?, ?, ?)",
            ("Tiling", 123, "m2"),
        )

    init_db(db_path)

    with get_connection(db_path) as connection:
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        row = connection.execute(
            "SELECT name, unit_price, unit FROM prices WHERE name = ?",
            ("Tiling",),
        ).fetchone()

    assert version == SCHEMA_VERSION
    assert dict(row) == {"name": "Tiling", "unit_price": 123, "unit": "m2"}
