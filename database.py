import sqlite3
from pathlib import Path

# Ruta por defecto de la base de datos local (gitignored via data/).
DEFAULT_DB_PATH = Path("data/app.db")


def get_connection(db_path=DEFAULT_DB_PATH):
    """Abre una conexión SQLite y aplica configuración básica."""
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db(db_path=DEFAULT_DB_PATH):
    """Crea las tablas necesarias si no existen y devuelve la ruta."""
    db_path = Path(db_path)
    with get_connection(db_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS prices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                unit_price REAL NOT NULL,
                unit TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS customers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT NOT NULL,
                email TEXT NOT NULL,
                address TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS quotes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL,
                customer_phone TEXT NOT NULL,
                customer_email TEXT NOT NULL,
                customer_address TEXT NOT NULL,
                total TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS quote_lines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                quote_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                unit TEXT NOT NULL,
                quantity REAL NOT NULL,
                subtotal TEXT NOT NULL,
                unit_cost TEXT,
                margin TEXT,
                internal_notes TEXT,
                FOREIGN KEY (quote_id) REFERENCES quotes(id)
            )
            """
        )
    return str(db_path)


def _normalize_unit_price(value):
    """Normaliza el precio para conservar enteros cuando no hay decimales."""
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def _price_row_to_dict(row):
    """Convierte una fila SQL de prices en el dict usado por la API/core."""
    return {
        "name": row["name"],
        "unit_price": _normalize_unit_price(row["unit_price"]),
        "unit": row["unit"],
    }


def list_prices(db_path=DEFAULT_DB_PATH):
    """Devuelve todos los items de precio guardados en SQLite."""
    with get_connection(db_path) as connection:
        rows = connection.execute(
            "SELECT name, unit_price, unit FROM prices ORDER BY id"
        ).fetchall()
    return [_price_row_to_dict(row) for row in rows]


def find_price_by_name(db_path=DEFAULT_DB_PATH, name=""):
    """Busca un item de precio por nombre exacto; devuelve dict o None."""
    with get_connection(db_path) as connection:
        row = connection.execute(
            "SELECT name, unit_price, unit FROM prices WHERE name = ?",
            (name,),
        ).fetchone()
    if row is None:
        return None
    return _price_row_to_dict(row)


def insert_price(db_path=DEFAULT_DB_PATH, item=None):
    """Inserta un item de precio y devuelve el dict guardado."""
    item = item or {}
    with get_connection(db_path) as connection:
        connection.execute(
            "INSERT INTO prices (name, unit_price, unit) VALUES (?, ?, ?)",
            (item["name"], item["unit_price"], item["unit"]),
        )
    return {
        "name": item["name"],
        "unit_price": item["unit_price"],
        "unit": item["unit"],
    }


def _customer_row_to_dict(row):
    """Convierte una fila SQL de customers en el dict usado por la API/core."""
    return {
        "name": row["name"],
        "phone": row["phone"],
        "email": row["email"],
        "address": row["address"],
    }


def list_customers(db_path=DEFAULT_DB_PATH):
    """Devuelve todos los clientes guardados en SQLite."""
    with get_connection(db_path) as connection:
        rows = connection.execute(
            "SELECT name, phone, email, address FROM customers ORDER BY id"
        ).fetchall()
    return [_customer_row_to_dict(row) for row in rows]


def find_customer_by_name(db_path=DEFAULT_DB_PATH, name=""):
    """Busca un cliente por nombre exacto; devuelve dict o None."""
    with get_connection(db_path) as connection:
        row = connection.execute(
            "SELECT name, phone, email, address FROM customers WHERE name = ?",
            (name,),
        ).fetchone()
    if row is None:
        return None
    return _customer_row_to_dict(row)


def insert_customer(db_path=DEFAULT_DB_PATH, customer=None):
    """Inserta un cliente y devuelve el dict guardado."""
    customer = customer or {}
    with get_connection(db_path) as connection:
        connection.execute(
            "INSERT INTO customers (name, phone, email, address) VALUES (?, ?, ?, ?)",
            (
                customer["name"],
                customer["phone"],
                customer["email"],
                customer["address"],
            ),
        )
    return {
        "name": customer["name"],
        "phone": customer["phone"],
        "email": customer["email"],
        "address": customer["address"],
    }
