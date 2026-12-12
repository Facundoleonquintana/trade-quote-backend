def create_customer(name, phone, email, address):
    """Crea un cliente y lo devuelve como diccionario."""
    return {
        "name": name,
        "phone": phone,
        "email": email,
        "address": address,
    }


def add_customer(customers, customer):
    """Agrega un cliente a la lista y devuelve la lista actualizada."""
    customers.append(customer)
    return customers


def find_customer_by_name(customers, name):
    """Devuelve el cliente cuyo nombre coincide, o None si no existe."""
    for customer in customers:
        if customer["name"] == name:
            return customer
    return None
