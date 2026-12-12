from customers import add_customer, create_customer, find_customer_by_name


def test_create_customer_returns_dict():
    customer = create_customer(
        "Jane Doe",
        "555-0100",
        "jane@example.com",
        "123 Main Street",
    )
    assert isinstance(customer, dict)
    assert customer == {
        "name": "Jane Doe",
        "phone": "555-0100",
        "email": "jane@example.com",
        "address": "123 Main Street",
    }


def test_create_customer_keeps_address():
    customer = create_customer(
        "John Smith",
        "555-0200",
        "john@example.com",
        "456 Oak Avenue",
    )
    assert customer["address"] == "456 Oak Avenue"


def test_add_customer_appends_to_list():
    customers = []
    customers = add_customer(
        customers,
        create_customer(
            "Jane Doe",
            "555-0100",
            "jane@example.com",
            "123 Main Street",
        ),
    )
    assert len(customers) == 1
    assert customers[0]["name"] == "Jane Doe"

    customers = add_customer(
        customers,
        create_customer(
            "John Smith",
            "555-0200",
            "john@example.com",
            "456 Oak Avenue",
        ),
    )
    assert len(customers) == 2
    assert customers[0]["name"] == "Jane Doe"
    assert customers[1]["email"] == "john@example.com"


def test_find_customer_by_name_returns_customer_or_none():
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
    assert find_customer_by_name(customers, "Jane Doe") == {
        "name": "Jane Doe",
        "phone": "555-0100",
        "email": "jane@example.com",
        "address": "123 Main Street",
    }
    assert find_customer_by_name(customers, "John Smith")["phone"] == "555-0200"
    assert find_customer_by_name(customers, "Nobody") is None
