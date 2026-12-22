from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from calculator import calculate_line, calculate_total
from customers import add_customer, create_customer, find_customer_by_name
from database import (
    DEFAULT_DB_PATH,
    find_price_by_name as db_find_price_by_name,
    init_db,
    insert_price as db_insert_price,
    list_prices as db_list_prices,
)
from pdf_export import export_quote_pdf
from price_library import create_price_item, find_item_by_name
from quote import build_quote, customer_view
from quote_storage import prepare_quote_for_json, restore_quote_from_json
from storage import load_json, save_json

@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Inicializa la base de datos SQLite al arrancar la app."""
    init_db(_app.state.db_path)
    yield


app = FastAPI(lifespan=lifespan)

# Rutas por defecto de los archivos. Los tests las cambian a tmp_path.
app.state.prices_path = Path("data/prices.json")
app.state.customers_path = Path("data/customers.json")
app.state.quotes_path = Path("data/quotes.json")
app.state.pdf_output_dir = Path("output/quotes")
app.state.db_path = DEFAULT_DB_PATH

# UI estática mínima (D1). Se monta en /static para no pisar rutas de la API.
STATIC_DIR = Path(__file__).resolve().parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def _load_prices():
    """Lee los precios desde SQLite."""
    return db_list_prices(app.state.db_path)


def _find_price(name: str):
    """Busca un precio por nombre exacto en SQLite."""
    return db_find_price_by_name(app.state.db_path, name)


def _load_customers():
    """Lee los clientes del archivo configurado; si no existe, devuelve una lista vacía."""
    if not app.state.customers_path.exists():
        return []
    return load_json(app.state.customers_path)


def _save_customers(customers):
    """Guarda la lista de clientes en el archivo configurado."""
    save_json(customers, app.state.customers_path)


def _load_quotes():
    """Lee los presupuestos del archivo configurado; si no existe, devuelve una lista vacía."""
    if not app.state.quotes_path.exists():
        return []
    return load_json(app.state.quotes_path)


def _save_quotes(quotes):
    """Guarda la lista de presupuestos en el archivo configurado."""
    save_json(quotes, app.state.quotes_path)


def _name_exists(items, name):
    """Comprueba si ya existe un item con ese nombre (comparación normalizada)."""
    normalized = name.casefold()
    return any(existing.get("name", "").strip().casefold() == normalized for existing in items)


class PriceItemCreate(BaseModel):
    """Forma del cuerpo JSON esperado al crear un item de precio."""

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1)
    unit_price: float = Field(gt=0)
    unit: str = Field(min_length=1)


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    """Sirve la pantalla mínima D1."""
    return FileResponse(STATIC_DIR / "index.html")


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
    item = _find_price(name)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="price item not found",
        )
    return item


@app.post("/prices", status_code=status.HTTP_201_CREATED)
def create_price(item: PriceItemCreate) -> dict:
    """Crea un item con el core, lo guarda en SQLite y devuelve el item creado."""
    items = _load_prices()
    if _name_exists(items, item.name):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="price item already exists",
        )
    new_item = create_price_item(item.name, item.unit_price, item.unit)
    db_insert_price(app.state.db_path, new_item)
    return new_item


class CustomerCreate(BaseModel):
    """Forma del cuerpo JSON esperado al crear un cliente."""

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1)
    phone: str = Field(min_length=1)
    email: str = Field(min_length=1)
    address: str = Field(min_length=1)


@app.get("/customers")
def get_customers() -> list[dict]:
    """Devuelve todos los clientes guardados."""
    return _load_customers()


@app.get("/customers/{name}")
def get_customer_by_name(name: str) -> dict:
    """Devuelve un cliente por nombre, o 404 si no existe."""
    customer = find_customer_by_name(_load_customers(), name)
    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="customer not found",
        )
    return customer


@app.post("/customers", status_code=status.HTTP_201_CREATED)
def create_customer_endpoint(customer: CustomerCreate) -> dict:
    """Crea un cliente con el core, lo guarda y devuelve el cliente creado."""
    customers = _load_customers()
    if _name_exists(customers, customer.name):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="customer already exists",
        )
    new_customer = create_customer(
        customer.name,
        customer.phone,
        customer.email,
        customer.address,
    )
    add_customer(customers, new_customer)
    _save_customers(customers)
    return new_customer


class QuoteItemInput(BaseModel):
    """Ítem pedido dentro de un presupuesto: nombre del precio y cantidad."""

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1)
    quantity: int | float = Field(gt=0)


class QuoteCreate(BaseModel):
    """Forma del cuerpo JSON esperado al crear un presupuesto."""

    model_config = ConfigDict(str_strip_whitespace=True)

    customer_name: str = Field(min_length=1)
    items: list[QuoteItemInput] = Field(min_length=1)


@app.get("/quotes")
def get_quotes() -> list[dict]:
    """Devuelve todos los presupuestos guardados."""
    return _load_quotes()


@app.post("/quotes", status_code=status.HTTP_201_CREATED)
def create_quote_endpoint(payload: QuoteCreate) -> dict:
    """Calcula un presupuesto con el core, lo guarda y lo devuelve (dinero en texto)."""
    customer = find_customer_by_name(_load_customers(), payload.customer_name)
    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="customer not found",
        )

    price_items = _load_prices()
    lines = []
    for item_input in payload.items:
        price_item = find_item_by_name(price_items, item_input.name)
        if price_item is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"price item not found: {item_input.name}",
            )
        try:
            line = calculate_line(price_item, item_input.quantity)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc
        lines.append(line)

    quote = build_quote(customer, lines, calculate_total(lines))
    prepared = prepare_quote_for_json(quote)

    quotes = _load_quotes()
    quotes.append(prepared)
    _save_quotes(quotes)
    return prepared


@app.get("/quotes/{quote_number}/pdf")
def get_quote_pdf(quote_number: int) -> FileResponse:
    """Genera y devuelve el PDF público de un presupuesto guardado (1-based)."""
    if quote_number < 1:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="quote not found",
        )

    quotes = _load_quotes()
    index = quote_number - 1
    if index >= len(quotes):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="quote not found",
        )

    quote = restore_quote_from_json(quotes[index])
    view = customer_view(quote)
    output_path = app.state.pdf_output_dir / f"quote-{quote_number}.pdf"
    export_quote_pdf(view, output_path)
    return FileResponse(output_path, media_type="application/pdf", filename=output_path.name)
