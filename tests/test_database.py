import sqlite3

import pytest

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
    assert "users" in names


def test_init_db_is_idempotent(tmp_path):
    db_path = tmp_path / "app.db"

    init_db(db_path)
    init_db(db_path)

    names = _table_names(db_path)
    assert names.count("prices") == 1
    assert names.count("customers") == 1
    assert names.count("quotes") == 1
    assert names.count("quote_lines") == 1
    assert names.count("users") == 1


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


def _create_v1_db(db_path):
    """Crea una DB en version 1 (sin name_key) con el esquema v1 completo."""
    from database import _create_schema_v1

    with get_connection(db_path) as connection:
        _create_schema_v1(connection)
        connection.execute("PRAGMA user_version = 1")


def test_init_db_migrates_v1_to_v2_with_name_key(tmp_path):
    db_path = tmp_path / "app.db"
    _create_v1_db(db_path)
    with get_connection(db_path) as connection:
        connection.execute(
            "INSERT INTO prices (name, unit_price, unit) VALUES (?, ?, ?)",
            ("  Tiling ", 123, "m2"),
        )
        connection.execute(
            "INSERT INTO customers (name, phone, email, address) VALUES (?, ?, ?, ?)",
            ("Jane Doe", "555-0100", "jane@example.com", "Main"),
        )

    init_db(db_path)

    with get_connection(db_path) as connection:
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        price_row = connection.execute(
            "SELECT name, name_key FROM prices"
        ).fetchone()
        customer_row = connection.execute(
            "SELECT name, name_key FROM customers"
        ).fetchone()
        indexes = {
            row["name"]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='index'"
            ).fetchall()
        }

    assert version == SCHEMA_VERSION
    assert price_row["name"] == "  Tiling "
    assert price_row["name_key"] == "tiling"
    assert customer_row["name"] == "Jane Doe"
    assert customer_row["name_key"] == "jane doe"
    assert {"idx_prices_name_key", "idx_customers_name_key"} <= indexes


def test_init_db_v1_to_v2_rolls_back_on_duplicate_names(tmp_path):
    db_path = tmp_path / "app.db"
    _create_v1_db(db_path)
    with get_connection(db_path) as connection:
        connection.execute(
            "INSERT INTO prices (name, unit_price, unit) VALUES (?, ?, ?)",
            ("Tiling", 123, "m2"),
        )
        connection.execute(
            "INSERT INTO prices (name, unit_price, unit) VALUES (?, ?, ?)",
            (" tiling ", 50, "m2"),
        )

    with pytest.raises(sqlite3.IntegrityError):
        init_db(db_path)

    with get_connection(db_path) as connection:
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        columns = {row["name"] for row in connection.execute("PRAGMA table_info(prices)")}
        rows = connection.execute("SELECT name FROM prices ORDER BY id").fetchall()

    assert version == 1
    assert "name_key" not in columns
    assert [row["name"] for row in rows] == ["Tiling", " tiling "]


def test_insert_price_enforces_case_insensitive_uniqueness(tmp_path):
    db_path = tmp_path / "app.db"
    init_db(db_path)

    from database import insert_price, list_prices

    inserted = insert_price(db_path, {"name": " Tiling ", "unit_price": 123, "unit": "m2"})
    assert inserted["name"] == " Tiling "

    with pytest.raises(sqlite3.IntegrityError):
        insert_price(db_path, {"name": "tiling", "unit_price": 50, "unit": "m2"})

    assert list_prices(db_path) == [{"name": " Tiling ", "unit_price": 123, "unit": "m2"}]


def test_insert_customer_enforces_case_insensitive_uniqueness(tmp_path):
    db_path = tmp_path / "app.db"
    init_db(db_path)

    from database import insert_customer, list_customers

    jane = {
        "name": " Jane Doe ",
        "phone": "555-0100",
        "email": "jane@example.com",
        "address": "Main",
    }
    inserted = insert_customer(db_path, jane)
    assert inserted["name"] == " Jane Doe "

    with pytest.raises(sqlite3.IntegrityError):
        insert_customer(
            db_path,
            {"name": "JANE DOE", "phone": "999", "email": "other@example.com", "address": "Oak"},
        )

    assert list_customers(db_path) == [jane]


def _create_v2_db(db_path):
    """Crea una DB en version 2 con tablas de negocio y datos existentes."""
    _create_v1_db(db_path)
    with get_connection(db_path) as connection:
        connection.execute("PRAGMA user_version = 2")
        connection.execute("ALTER TABLE prices ADD COLUMN name_key TEXT")
        connection.execute("ALTER TABLE customers ADD COLUMN name_key TEXT")
        connection.execute("CREATE UNIQUE INDEX idx_prices_name_key ON prices(name_key)")
        connection.execute("CREATE UNIQUE INDEX idx_customers_name_key ON customers(name_key)")
        connection.execute(
            "INSERT INTO prices (name, name_key, unit_price, unit) VALUES (?, ?, ?, ?)",
            ("Tiling", "tiling", 123, "m2"),
        )
        connection.execute(
            "INSERT INTO customers (name, name_key, phone, email, address) VALUES (?, ?, ?, ?, ?)",
            ("Jane Doe", "jane doe", "555-0100", "jane@example.com", "Main"),
        )


def test_init_db_migrates_v2_to_v3_without_losing_data(tmp_path):
    db_path = tmp_path / "app.db"
    _create_v2_db(db_path)

    init_db(db_path)
    init_db(db_path)

    with get_connection(db_path) as connection:
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        indexes = {
            row["name"]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='index'"
            ).fetchall()
        }
        price_row = connection.execute("SELECT name, name_key FROM prices").fetchone()
        customer_row = connection.execute("SELECT name, name_key FROM customers").fetchone()

    assert version == SCHEMA_VERSION == 4
    assert "idx_users_username" in indexes
    assert "users" in _table_names(db_path)
    assert dict(price_row) == {"name": "Tiling", "name_key": "tiling"}
    assert dict(customer_row) == {"name": "Jane Doe", "name_key": "jane doe"}


def _create_v3_db(db_path):
    """Crea una DB en version 3 con un presupuesto existente (sin trazabilidad)."""
    from database import _create_schema_v1, _migrate_to_v3

    with get_connection(db_path) as connection:
        connection.isolation_level = None
        connection.execute("BEGIN IMMEDIATE")
        _create_schema_v1(connection)
        _migrate_to_v3(connection)
        connection.execute("PRAGMA user_version = 3")
        connection.execute(
            """
            INSERT INTO quotes (
                customer_name, customer_phone, customer_email, customer_address, total
            ) VALUES (?, ?, ?, ?, ?)
            """,
            ("Jane Doe", "555-0100", "jane@example.com", "Main", "1845"),
        )
        connection.execute(
            """
            INSERT INTO quote_lines (quote_id, name, unit, quantity, subtotal)
            VALUES (1, 'Tiling', 'm2', 15, '1845')
            """,
        )
        connection.execute("COMMIT")


def test_init_db_migrates_v3_to_v4_without_losing_data(tmp_path):
    db_path = tmp_path / "app.db"
    _create_v3_db(db_path)

    init_db(db_path)
    init_db(db_path)

    with get_connection(db_path) as connection:
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        indexes = {
            row["name"]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='index'"
            ).fetchall()
        }
        quote_row = connection.execute(
            "SELECT customer_name, total, created_at, created_by FROM quotes"
        ).fetchone()
        line_row = connection.execute(
            "SELECT name, subtotal FROM quote_lines"
        ).fetchone()

    assert version == SCHEMA_VERSION == 4
    assert "idx_quotes_created_at" in indexes
    assert quote_row["customer_name"] == "Jane Doe"
    assert quote_row["total"] == "1845"
    assert quote_row["created_at"].endswith("Z")
    assert quote_row["created_by"] is None
    assert dict(line_row) == {"name": "Tiling", "subtotal": "1845"}


def test_insert_quote_stores_traceability_without_changing_quote_dicts(tmp_path):
    from database import get_quote, insert_quote, list_quotes

    db_path = tmp_path / "app.db"
    init_db(db_path)
    quote = {
        "customer": {"name": "Jane Doe", "phone": "1", "email": "j@e.com", "address": "Main"},
        "lines": [{"name": "Tiling", "unit": "m2", "quantity": 1, "subtotal": "123"}],
        "total": "123",
    }
    saved = insert_quote(
        db_path, quote, created_at="2026-12-24T10:00:00Z", created_by="api.tester"
    )

    assert saved == quote
    assert list_quotes(db_path) == [quote]
    assert get_quote(db_path, 1) == quote
    with get_connection(db_path) as connection:
        row = connection.execute("SELECT created_at, created_by FROM quotes").fetchone()
    assert dict(row) == {"created_at": "2026-12-24T10:00:00Z", "created_by": "api.tester"}


def test_insert_quote_defaults_created_at_and_created_by(tmp_path):
    from database import insert_quote

    db_path = tmp_path / "app.db"
    init_db(db_path)
    insert_quote(
        db_path,
        {
            "customer": {"name": "Jane Doe", "phone": "1", "email": "j@e.com", "address": "Main"},
            "lines": [],
            "total": "0",
        },
    )

    with get_connection(db_path) as connection:
        row = connection.execute("SELECT created_at, created_by FROM quotes").fetchone()
    assert row["created_at"].endswith("Z")
    assert row["created_by"] is None


def test_list_quote_history_orders_newest_first(tmp_path):
    from database import insert_quote, list_quote_history

    db_path = tmp_path / "app.db"
    init_db(db_path)

    insert_quote(
        db_path,
        _quote_for("First", "10"),
        created_at="2026-12-20T08:00:00Z",
        created_by="alice",
    )
    insert_quote(
        db_path,
        _quote_for("Second", "20"),
        created_at="2026-12-24T09:30:00Z",
        created_by="bob",
    )
    # Misma fecha: desempata por id descendente.
    insert_quote(
        db_path,
        _quote_for("Third", "30"),
        created_at="2026-12-24T09:30:00Z",
        created_by=None,
    )

    assert list_quote_history(db_path) == [
        {
            "quote_number": 3,
            "customer_name": "Third",
            "total": "30",
            "created_at": "2026-12-24T09:30:00Z",
            "created_by": None,
        },
        {
            "quote_number": 2,
            "customer_name": "Second",
            "total": "20",
            "created_at": "2026-12-24T09:30:00Z",
            "created_by": "bob",
        },
        {
            "quote_number": 1,
            "customer_name": "First",
            "total": "10",
            "created_at": "2026-12-20T08:00:00Z",
            "created_by": "alice",
        },
    ]


def _quote_for(name, total):
    """Construye un presupuesto minimo valido para tests de historial."""
    return {
        "customer": {"name": name, "phone": "1", "email": "j@e.com", "address": "Main"},
        "lines": [],
        "total": total,
    }


def _seed_history_quotes(db_path):
    """Inserta tres presupuestos con fechas, clientes y autores distintos."""
    from database import insert_quote

    insert_quote(
        db_path,
        _quote_for("Jane Doe", "10"),
        created_at="2026-12-20T08:00:00Z",
        created_by="alice",
    )
    insert_quote(
        db_path,
        _quote_for("John Smith", "20"),
        created_at="2026-12-24T09:30:00Z",
        created_by="bob",
    )
    insert_quote(
        db_path,
        _quote_for("Janet Doe", "30"),
        created_at="2026-12-24T11:00:00Z",
        created_by="alice",
    )


def test_list_quote_history_filters_customer_case_insensitively(tmp_path):
    from database import list_quote_history

    db_path = tmp_path / "app.db"
    init_db(db_path)
    _seed_history_quotes(db_path)

    assert [entry["quote_number"] for entry in list_quote_history(db_path, customer="  jane dOe  ")] == [1]
    assert [entry["quote_number"] for entry in list_quote_history(db_path, customer=" JANE ")] == [3, 1]
    assert list_quote_history(db_path, customer="   ") == list_quote_history(db_path)
    # El filtro es literal: no interpreta comodines LIKE.
    assert list_quote_history(db_path, customer="%") == []


def test_list_quote_history_paginates_with_or_without_limit(tmp_path):
    from database import list_quote_history

    db_path = tmp_path / "app.db"
    init_db(db_path)
    _seed_history_quotes(db_path)

    assert [e["quote_number"] for e in list_quote_history(db_path, limit=2)] == [3, 2]
    assert [e["quote_number"] for e in list_quote_history(db_path, limit=2, offset=1)] == [2, 1]
    assert [e["quote_number"] for e in list_quote_history(db_path, offset=2)] == [1]
    assert [e["quote_number"] for e in list_quote_history(db_path, customer="doe", limit=1, offset=1)] == [1]


def test_get_quote_by_number_includes_meta_without_changing_get_quote(tmp_path):
    from database import get_quote, get_quote_by_number, insert_quote

    db_path = tmp_path / "app.db"
    init_db(db_path)
    quote = {
        "customer": {"name": "Jane Doe", "phone": "1", "email": "j@e.com", "address": "Main"},
        "lines": [{"name": "Tiling", "unit": "m2", "quantity": 1, "subtotal": "123"}],
        "total": "123",
    }
    insert_quote(
        db_path,
        quote,
        created_at="2026-12-24T10:00:00Z",
        created_by="alice",
    )

    assert get_quote(db_path, 1) == quote
    assert get_quote_by_number(db_path, 1) == {
        "customer": quote["customer"],
        "lines": quote["lines"],
        "total": quote["total"],
        "quote_number": 1,
        "created_at": "2026-12-24T10:00:00Z",
        "created_by": "alice",
    }
    assert get_quote_by_number(db_path, 2) is None
