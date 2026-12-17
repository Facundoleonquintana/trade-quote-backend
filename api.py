from pathlib import Path

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel

from price_library import add_item, create_price_item, find_item_by_name
from storage import load_json, save_json

app = FastAPI()

# Ruta por defecto del archivo de precios. Los tests la cambian a tmp_path.
app.state.prices_path = Path("data/prices.json")


def _load_prices():
    """Lee los precios del archivo configurado; si no existe, devuelve una lista vacía."""
    if not app.state.prices_path.exists():
        return []
    return load_json(app.state.prices_path)


def _save_prices(items):
    """Guarda la lista de precios en el archivo configurado."""
    save_json(items, app.state.prices_path)


class PriceItemCreate(BaseModel):
    """Forma del cuerpo JSON esperado al crear un item de precio."""

    name: str
    unit_price: float
    unit: str


@app.get("/health")
def health() -> dict[str, str]:
    """Verifica que el servicio de la API esté activo y respondiendo."""
    return {"status": "ok"}


@app.get("/prices")
def get_prices() -> list[dict]:
    """Devuelve todos los items de la librería de precios."""
    return _load_prices()


@app.get("/prices/{name}")
def get_price_by_name(name: str) -> dict:
    """Devuelve un item por nombre, o 404 si no existe."""
    item = find_item_by_name(_load_prices(), name)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="price item not found",
        )
    return item


@app.post("/prices", status_code=status.HTTP_201_CREATED)
def create_price(item: PriceItemCreate) -> dict:
    """Crea un item con el core, lo guarda y devuelve el item creado."""
    items = _load_prices()
    new_item = create_price_item(item.name, item.unit_price, item.unit)
    add_item(items, new_item)
    _save_prices(items)
    return new_item
