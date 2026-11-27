



def create_price_item(name, unit_price, unit):
    """Building one reusable price library item"""
    item = {}
    item["name"] = name
    item["unit_price"] = unit_price 
    item["unit"] = unit
    return item

item = create_price_item("Tiling", 123, "m2")
assert isinstance(item, dict)
assert item == {"name": "Tiling", "unit_price": 123, "unit": "m2"}
assert create_price_item("Concreting", 250, "m2")["unit_price"] == 250
print("All checks passed")



     

