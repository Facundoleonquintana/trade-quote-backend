import sqlite3

from database import get_connection, init_db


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
