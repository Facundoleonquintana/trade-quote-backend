import hashlib
import hmac
import secrets
import sqlite3
from datetime import datetime, timezone

from database import DEFAULT_DB_PATH, get_connection

# PBKDF2 con SHA-256: incluido en la biblioteca estandar, sin dependencias nuevas.
_HASH_NAME = "sha256"
_PBKDF2_ROUNDS = 200_000
_SALT_BYTES = 16


def normalize_username(username):
    """Normaliza el nombre de usuario igual que los nombres de la API."""
    return username.strip().casefold()


def hash_password(password, salt=None, rounds=_PBKDF2_ROUNDS):
    """Deriva un hash con sal aleatoria y devuelve 'algoritmo$iteraciones$sal$hash'."""
    if not password:
        raise ValueError("password cannot be empty")
    if rounds < 1:
        raise ValueError("invalid password hash")
    salt = salt or secrets.token_hex(_SALT_BYTES)
    derived = hashlib.pbkdf2_hmac(
        _HASH_NAME,
        password.encode("utf-8"),
        bytes.fromhex(salt),
        rounds,
    )
    return f"pbkdf2_{_HASH_NAME}${rounds}${salt}${derived.hex()}"


def verify_password(password, stored_hash):
    """Comprueba la contraseña contra el hash guardado usando comparacion segura."""
    try:
        algorithm, rounds, salt, _expected = stored_hash.split("$")
        if algorithm != f"pbkdf2_{_HASH_NAME}":
            return False
        candidate = hash_password(password, salt=salt, rounds=int(rounds))
    except (AttributeError, TypeError, ValueError):
        return False
    return hmac.compare_digest(candidate, stored_hash)


def create_user(db_path=DEFAULT_DB_PATH, username="", password=""):
    """Crea un usuario con contraseña hasheada y devuelve sus datos publicos."""
    normalized = normalize_username(username)
    if not normalized:
        raise ValueError("username cannot be empty")
    password_hash = hash_password(password)
    created_at = datetime.now(timezone.utc).isoformat()
    try:
        with get_connection(db_path) as connection:
            connection.execute(
                "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
                (normalized, password_hash, created_at),
            )
    except sqlite3.IntegrityError as exc:
        raise ValueError("username already exists") from exc
    return {"username": normalized, "created_at": created_at}


def authenticate_user(db_path=DEFAULT_DB_PATH, username="", password=""):
    """Valida usuario y contraseña; devuelve el usuario o lanza ValueError."""
    normalized = normalize_username(username)
    with get_connection(db_path) as connection:
        row = connection.execute(
            "SELECT username, password_hash FROM users WHERE username = ?",
            (normalized,),
        ).fetchone()
    if row is None or not verify_password(password, row["password_hash"]):
        raise ValueError("invalid credentials")
    return {"username": row["username"]}
