from price_library import add_item, create_price_item, find_item_by_name, quote_line_total


def test_create_price_item_returns_dict():
    item = create_price_item("Tiling", 123, "m2")
    assert isinstance(item, dict)
    assert item == {"name": "Tiling", "unit_price": 123, "unit": "m2"}


def test_create_price_item_keeps_unit_price():
    item = create_price_item("Concreting", 250, "m2")
    assert item["unit_price"] == 250


def test_add_item_appends_to_list():
    library = []
    library = add_item(library, create_price_item("Tiling", 123, "m2"))
    assert len(library) == 1
    assert library[0]["name"] == "Tiling"

    library = add_item(library, create_price_item("Concreting", 250, "m2"))
    assert len(library) == 2
    assert library[0]["name"] == "Tiling"
    assert library[1]["name"] == "Concreting"


def test_quote_line_total_multiplies_by_quantity():
    tiling = create_price_item("Tiling", 123, "m2")
    assert quote_line_total(tiling, 15) == 1845
    assert quote_line_total(tiling, 0) == 0
    assert quote_line_total(create_price_item("Concreting", 250, "m2"), 2) == 500


def test_find_item_by_name_returns_item_or_none():
    library = [
        create_price_item("Tiling", 123, "m2"),
        create_price_item("Concreting", 250, "m2"),
    ]
    assert find_item_by_name(library, "Tiling") == {
        "name": "Tiling",
        "unit_price": 123,
        "unit": "m2",
    }
    assert find_item_by_name(library, "Concreting")["unit_price"] == 250
    assert find_item_by_name(library, "Roofing") is None
