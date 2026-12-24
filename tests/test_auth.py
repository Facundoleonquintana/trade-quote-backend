import pytest

from auth import (
    authenticate_user,
    create_user,
    hash_password,
    normalize_username,
    verify_password,
)
from database import get_connection, init_db


@pytest.fixture
def db_path(tmp_path):
    path = tmp_path / "app.db"
    init_db(path)
    return path


def test_normalize_username_strips_and_casefolds():
    assert normalize_username("  Jane.Doe  ") == "jane.doe"


def test_hash_password_uses_random_salt():
    first = hash_password("secret123")
    second = hash_password("secret123")

    assert first != second
    assert first.startswith("pbkdf2_sha256$200000$")
    assert len(first.split("$")) == 4


def test_verify_password_accepts_correct_password_and_rejects_wrong_one():
    stored = hash_password("secret123")

    assert verify_password("secret123", stored) is True
    assert verify_password("wrong", stored) is False
    assert verify_password("secret123", "malformed") is False


def test_create_user_hashes_password_and_returns_public_fields(db_path):
    created = create_user(db_path, "  Jane.Doe ", "secret123")

    assert created["username"] == "jane.doe"
    assert "password_hash" not in created
    assert "created_at" in created

    with get_connection(db_path) as connection:
        row = connection.execute(
            "SELECT username, password_hash FROM users WHERE username = ?",
            ("jane.doe",),
        ).fetchone()

    assert row["username"] == "jane.doe"
    assert row["password_hash"] != "secret123"
    assert verify_password("secret123", row["password_hash"]) is True


def test_create_user_rejects_empty_username_or_password(db_path):
    with pytest.raises(ValueError, match="username cannot be empty"):
        create_user(db_path, "   ", "secret123")

    with pytest.raises(ValueError, match="password cannot be empty"):
        create_user(db_path, "jane.doe", "")


def test_create_user_rejects_duplicate_username_case_insensitive(db_path):
    create_user(db_path, "Jane.Doe", "secret123")

    with pytest.raises(ValueError, match="username already exists"):
        create_user(db_path, " jane.doe ", "other")


def test_authenticate_user_valid_credentials(db_path):
    create_user(db_path, "Jane.Doe", "secret123")

    assert authenticate_user(db_path, " JANE.DOE ", "secret123") == {
        "username": "jane.doe"
    }


def test_authenticate_user_rejects_wrong_password_or_unknown_user(db_path):
    create_user(db_path, "Jane.Doe", "secret123")

    with pytest.raises(ValueError, match="invalid credentials"):
        authenticate_user(db_path, "Jane.Doe", "wrong")

    with pytest.raises(ValueError, match="invalid credentials"):
        authenticate_user(db_path, "Unknown", "secret123")
