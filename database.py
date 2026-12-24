import sqlite3
from datetime import datetime, timezone
from pathlib import Path

# Ruta por defecto de la base de datos local (gitignored via data/).
DEFAULT_DB_PATH = Path("data/app.db")

# Version actual del esquema. Se guarda en PRAGMA user_version.
SCHEMA_VERSION = 4


def get_connection(db_path=DEFAULT_DB_PATH):
    """Abre una conexion SQLite y aplica configuracion basica."""
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db(db_path=DEFAULT_DB_PATH):
    """Crea o migra el esquema SQLite de forma atomica y devuelve la ruta."""
    db_path = Path(db_path)
    connection = get_connection(db_path)
    # Transaccion explicita: incluye DDL y PRAGMA user_version en el mismo rollback.
    connection.isolation_level = None
    try:
        connection.execute("BEGIN IMMEDIATE")
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        if version > SCHEMA_VERSION:
            raise RuntimeError(f"unsupported database schema version: {version}")
        if version < 1:
            _create_schema_v1(connection)
            connection.execute("PRAGMA user_version = 1")
            version = 1
        if version < 2:
            _migrate_to_v2(connection)
            # Se marca la version solo despues de crear columnas, backfill e indices.
            connection.execute("PRAGMA user_version = 2")
            version = 2
        if version < 3:
            _migrate_to_v3(connection)
            connection.execute("PRAGMA user_version = 3")
            version = 3
        if version < 4:
            _migrate_to_v4(connection)
            connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        connection.execute("COMMIT")
    except Exception:
        connection.execute("ROLLBACK")
        raise
    finally:
        connection.close()
    return str(db_path)


def _create_schema_v1(connection):
    """Crea el esquema inicial (v1) sin borrar datos existentes."""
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


def _normalize_name(name):
    """Normaliza un nombre igual que la API (sin espacios ni diferencia de caso)."""
    return name.strip().casefold()


def _migrate_to_v2(connection):
    """Agrega name_key, rellena filas existentes y crea indices unicos."""
    for table in ("prices", "customers"):
        columns = {
            row["name"]
            for row in connection.execute(f"PRAGMA table_info({table})").fetchall()
        }
        if "name_key" not in columns:
            connection.execute(f"ALTER TABLE {table} ADD COLUMN name_key TEXT")
        rows = connection.execute(f"SELECT id, name FROM {table}").fetchall()
        for row in rows:
            connection.execute(
                f"UPDATE {table} SET name_key = ? WHERE id = ?",
                (_normalize_name(row["name"]), row["id"]),
            )
        connection.execute(
            f"CREATE UNIQUE INDEX IF NOT EXISTS idx_{table}_name_key ON {table}(name_key)"
        )


def _migrate_to_v3(connection):
    """Crea la tabla de usuarios con nombre unico, sin tocar datos existentes."""
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    connection.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_users_username ON users(username)"
    )


def _utc_now_iso():
    """Devuelve el instante actual en UTC formateado como ISO-8601."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _migrate_to_v4(connection):
    """Agrega trazabilidad (created_at, created_by) a quotes sin tocar datos existentes."""
    columns = {
        row["name"]
        for row in connection.execute("PRAGMA table_info(quotes)").fetchall()
    }
    if "created_at" not in columns:
        connection.execute(
            "ALTER TABLE quotes ADD COLUMN created_at TEXT NOT NULL DEFAULT ''"
        )
    if "created_by" not in columns:
        connection.execute("ALTER TABLE quotes ADD COLUMN created_by TEXT")
    # Backfill: las filas anteriores a v4 reciben la marca de la migracion.
    connection.execute(
        "UPDATE quotes SET created_at = ? WHERE created_at = ''",
        (_utc_now_iso(),),
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_quotes_created_at ON quotes(created_at, id)"
    )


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
            "INSERT INTO prices (name, name_key, unit_price, unit) VALUES (?, ?, ?, ?)",
            (
                item["name"],
                _normalize_name(item["name"]),
                item["unit_price"],
                item["unit"],
            ),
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
            """
            INSERT INTO customers (name, name_key, phone, email, address)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                customer["name"],
                _normalize_name(customer["name"]),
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


def _quote_row_to_dict(row):
    """Convierte una fila SQL de quotes en la estructura base del presupuesto."""
    return {
        "id": row["id"],
        "customer": {
            "name": row["customer_name"],
            "phone": row["customer_phone"],
            "email": row["customer_email"],
            "address": row["customer_address"],
        },
        "total": row["total"],
        "lines": [],
    }


def _quote_line_row_to_dict(row):
    """Convierte una fila SQL de quote_lines en el dict de linea de la API."""
    line = {
        "name": row["name"],
        "unit": row["unit"],
        "quantity": row["quantity"],
        "subtotal": row["subtotal"],
    }
    # Campos internos opcionales: solo se incluyen si existen.
    for field in ("unit_cost", "margin", "internal_notes"):
        value = row[field]
        if value is not None:
            line[field] = value
    # Normaliza cantidades enteras (ej. 15.0 -> 15) para mantener compatibilidad.
    quantity = line["quantity"]
    if isinstance(quantity, float) and quantity.is_integer():
        line["quantity"] = int(quantity)
    return line


def insert_quote(db_path=DEFAULT_DB_PATH, quote=None, created_at=None, created_by=None):
    """Inserta un presupuesto y sus lineas en una transaccion y devuelve la quote guardada."""
    quote = quote or {}
    customer = quote.get("customer", {})
    created_at = created_at or _utc_now_iso()
    with get_connection(db_path) as connection:
        cursor = connection.execute(
            """
            INSERT INTO quotes (
                customer_name, customer_phone, customer_email, customer_address,
                total, created_at, created_by
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                customer.get("name"),
                customer.get("phone"),
                customer.get("email"),
                customer.get("address"),
                quote.get("total"),
                created_at,
                created_by,
            ),
        )
        quote_id = cursor.lastrowid
        for line in quote.get("lines", []):
            connection.execute(
                """
                INSERT INTO quote_lines (
                    quote_id, name, unit, quantity, subtotal, unit_cost, margin, internal_notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    quote_id,
                    line.get("name"),
                    line.get("unit"),
                    line.get("quantity"),
                    line.get("subtotal"),
                    line.get("unit_cost"),
                    line.get("margin"),
                    line.get("internal_notes"),
                ),
            )
    return get_quote(db_path, quote_id)


def list_quotes(db_path=DEFAULT_DB_PATH):
    """Devuelve todos los presupuestos guardados en SQLite (en orden de id)."""
    with get_connection(db_path) as connection:
        quote_rows = connection.execute(
            """
            SELECT id, customer_name, customer_phone, customer_email, customer_address, total
            FROM quotes
            ORDER BY id
            """
        ).fetchall()
        quotes = []
        for row in quote_rows:
            quote = _quote_row_to_dict(row)
            line_rows = connection.execute(
                """
                SELECT name, unit, quantity, subtotal, unit_cost, margin, internal_notes
                FROM quote_lines
                WHERE quote_id = ?
                ORDER BY id
                """,
                (row["id"],),
            ).fetchall()
            quote["lines"] = [_quote_line_row_to_dict(line_row) for line_row in line_rows]
            quote.pop("id", None)
            quotes.append(quote)
    return quotes


def _fetch_quote(connection, quote_number, include_meta=False):
    """Carga un presupuesto con sus lineas; si include_meta, agrega numero y trazabilidad."""
    row = connection.execute(
        """
        SELECT id, customer_name, customer_phone, customer_email, customer_address,
               total, created_at, created_by
        FROM quotes
        WHERE id = ?
        """,
        (quote_number,),
    ).fetchone()
    if row is None:
        return None
    quote = _quote_row_to_dict(row)
    quote.pop("id", None)
    line_rows = connection.execute(
        """
        SELECT name, unit, quantity, subtotal, unit_cost, margin, internal_notes
        FROM quote_lines
        WHERE quote_id = ?
        ORDER BY id
        """,
        (row["id"],),
    ).fetchall()
    quote["lines"] = [_quote_line_row_to_dict(line_row) for line_row in line_rows]
    if include_meta:
        quote["quote_number"] = row["id"]
        quote["created_at"] = row["created_at"]
        quote["created_by"] = row["created_by"]
    return quote


def get_quote(db_path=DEFAULT_DB_PATH, quote_number=0):
    """Devuelve un presupuesto por numero (id 1-based) o None si no existe."""
    with get_connection(db_path) as connection:
        return _fetch_quote(connection, quote_number)


def get_quote_by_number(db_path=DEFAULT_DB_PATH, quote_number=0):
    """Devuelve el detalle con numero y trazabilidad, o None si no existe."""
    with get_connection(db_path) as connection:
        return _fetch_quote(connection, quote_number, include_meta=True)


def list_quote_history(db_path=DEFAULT_DB_PATH, customer=None, limit=None, offset=None):
    """Devuelve un resumen de presupuestos (mas reciente primero) con filtro y paginacion."""
    clauses = []
    params = []
    if customer and customer.strip():
        clauses.append("instr(lower(customer_name), lower(?)) > 0")
        params.append(customer.strip())
    sql = """
        SELECT id, customer_name, total, created_at, created_by
        FROM quotes
    """
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY created_at DESC, id DESC"
    if limit is not None or offset is not None:
        sql += " LIMIT ? OFFSET ?"
        params.extend([limit if limit is not None else -1, offset or 0])
    with get_connection(db_path) as connection:
        rows = connection.execute(sql, params).fetchall()
    return [
        {
            "quote_number": row["id"],
            "customer_name": row["customer_name"],
            "total": row["total"],
            "created_at": row["created_at"],
            "created_by": row["created_by"],
        }
        for row in rows
    ]
