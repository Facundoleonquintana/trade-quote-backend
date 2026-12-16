import json

import pytest

from price_library import create_price_item
from storage import load_json, save_json


def test_save_json_returns_path_string(tmp_path):
    data_path = tmp_path / "prices.json"
    result = save_json([], data_path)
    assert result == str(data_path)


def test_save_json_creates_file_with_valid_json(tmp_path):
    data_path = tmp_path / "prices.json"
    items = [
        create_price_item("Tiling", 123, "m2"),
        create_price_item("Paint", "19.99", "litre"),
    ]
    save_json(items, data_path)
    assert data_path.exists()
    assert json.loads(data_path.read_text(encoding="utf-8")) == items


def test_save_json_creates_parent_directories(tmp_path):
    data_path = tmp_path / "nested" / "data" / "prices.json"
    save_json([], data_path)
    assert data_path.exists()


def test_save_json_keeps_unicode_readable(tmp_path):
    data_path = tmp_path / "items.json"
    items = [{"name": "Baño", "unit_price": 50, "unit": "m2"}]
    save_json(items, data_path)
    text = data_path.read_text(encoding="utf-8")
    assert "Baño" in text


def test_load_json_returns_saved_data(tmp_path):
    data_path = tmp_path / "prices.json"
    items = [create_price_item("Tiling", 123, "m2")]
    save_json(items, data_path)
    assert load_json(data_path) == items


def test_load_json_reads_plain_json_file(tmp_path):
    data_path = tmp_path / "data.json"
    data_path.write_text(
        '{"name": "Tiling", "unit_price": 123, "unit": "m2"}',
        encoding="utf-8",
    )
    assert load_json(data_path) == {
        "name": "Tiling",
        "unit_price": 123,
        "unit": "m2",
    }


def test_load_json_raises_if_file_missing(tmp_path):
    missing_path = tmp_path / "missing.json"
    with pytest.raises(FileNotFoundError):
        load_json(missing_path)


def test_load_json_raises_on_invalid_json(tmp_path):
    data_path = tmp_path / "broken.json"
    data_path.write_text("{not valid json", encoding="utf-8")
    with pytest.raises(json.JSONDecodeError):
        load_json(data_path)


def test_price_library_round_trip(tmp_path):
    data_path = tmp_path / "prices.json"
    items = [
        create_price_item("Tiling", 123, "m2"),
        create_price_item("Paint", "19.99", "litre"),
    ]
    save_json(items, data_path)
    loaded = load_json(data_path)
    assert loaded == items
