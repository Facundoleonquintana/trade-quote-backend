def create_customer(name, phone, email, address):
    """Crea un cliente y lo devuelve como diccionario."""
    return {
        "name": name,
        "phone": phone,
        "email": email,
        "address": address,
    }


def add_customer (customers, customer):
    """Agrega un cliente a la lista y devuelve la lista actualizada."""
    customers.append(customer)
    return customers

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
assert create_customer(
    "John Smith",
    "555-0200",
    "john@example.com",
    "456 Oak Avenue",
)["address"] == "456 Oak Avenue"
print("Customer checks passed")

# ---- add_customer ----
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
print("Add customer checks passed")
