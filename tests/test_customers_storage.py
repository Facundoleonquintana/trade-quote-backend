from customers import create_customer, find_customer_by_name
from storage import load_json, save_json


def test_customers_round_trip(tmp_path):
    data_path = tmp_path / "customers.json"
    customers = [
        create_customer(
            "Jane Doe",
            "555-0100",
            "jane@example.com",
            "123 Main Street",
        ),
        create_customer(
            "John Smith",
            "555-0200",
            "john@example.com",
            "456 Oak Avenue",
        ),
    ]
    save_json(customers, data_path)
    assert load_json(data_path) == customers


def test_empty_customers_round_trip(tmp_path):
    data_path = tmp_path / "customers.json"
    save_json([], data_path)
    assert load_json(data_path) == []


def test_customer_unicode_round_trip(tmp_path):
    data_path = tmp_path / "customers.json"
    customers = [
        create_customer(
            "José Núñez",
            "555-0300",
            "jose@example.com",
            "Calle Baño 123",
        ),
    ]
    save_json(customers, data_path)
    text = data_path.read_text(encoding="utf-8")
    assert "José Núñez" in text
    assert "Calle Baño 123" in text
    assert load_json(data_path) == customers


def test_loaded_customers_work_with_find_customer_by_name(tmp_path):
    data_path = tmp_path / "customers.json"
    customers = [
        create_customer(
            "Jane Doe",
            "555-0100",
            "jane@example.com",
            "123 Main Street",
        ),
        create_customer(
            "John Smith",
            "555-0200",
            "john@example.com",
            "456 Oak Avenue",
        ),
    ]
    save_json(customers, data_path)
    loaded = load_json(data_path)
    assert find_customer_by_name(loaded, "Jane Doe") == customers[0]
