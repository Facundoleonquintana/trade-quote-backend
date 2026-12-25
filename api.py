import os
import secrets
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, Query, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from auth import authenticate_user as db_authenticate_user
from auth import create_user as db_create_user
from calculator import calculate_line, calculate_total
from customers import create_customer
from database import (
    DEFAULT_DB_PATH,
    find_customer_by_name as db_find_customer_by_name,
    find_price_by_name as db_find_price_by_name,
    get_quote as db_get_quote,
    get_quote_by_number as db_get_quote_by_number,
    init_db,
    insert_customer as db_insert_customer,
    insert_price as db_insert_price,
    insert_quote as db_insert_quote,
    list_customers as db_list_customers,
    list_prices as db_list_prices,
    list_quote_history as db_list_quote_history,
    list_quotes as db_list_quotes,
)
from pdf_export import export_quote_pdf
from price_library import create_price_item, find_item_by_name
from quote import build_quote, customer_view
from quote_storage import prepare_quote_for_json, restore_quote_from_json
from tokens import create_token, verify_token

DEFAULT_PDF_OUTPUT_DIR = Path("output/quotes")


def _is_production() -> bool:
    """Regla explicita: solo APP_ENV=production activa el modo produccion."""
    return os.environ.get("APP_ENV", "").strip().casefold() == "production"


def _configured_db_path() -> Path:
    """Lee DATABASE_PATH; usa la ruta por defecto si no esta definida."""
    return Path(os.environ.get("DATABASE_PATH") or str(DEFAULT_DB_PATH))


def _configured_pdf_output_dir() -> Path:
    """Lee PDF_OUTPUT_DIR; usa la ruta por defecto si no esta definida."""
    return Path(os.environ.get("PDF_OUTPUT_DIR") or str(DEFAULT_PDF_OUTPUT_DIR))


def _resolve_auth_secret(configured_secret: str | None = None) -> str:
    """Resuelve el secreto de tokens. En produccion exige TRADE_QUOTE_SECRET."""
    secret = (
        os.environ.get("TRADE_QUOTE_SECRET")
        if configured_secret is None
        else configured_secret
    )
    if secret:
        return secret
    if _is_production():
        raise RuntimeError(
            "TRADE_QUOTE_SECRET is required when APP_ENV=production. "
            "Set TRADE_QUOTE_SECRET before starting the server."
        )
    # En desarrollo/tests: secreto aleatorio efimero (no hardcoded).
    return secrets.token_hex(32)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Inicializa la base de datos SQLite y el secreto de tokens al arrancar."""
    init_db(_app.state.db_path)
    Path(_app.state.pdf_output_dir).mkdir(parents=True, exist_ok=True)
    if _app.state.auth_secret is None:
        _app.state.auth_secret = _resolve_auth_secret()
    yield


app = FastAPI(lifespan=lifespan)

# Rutas por defecto. Los tests las cambian a tmp_path.
app.state.db_path = _configured_db_path()
app.state.pdf_output_dir = _configured_pdf_output_dir()
app.state.auth_secret = None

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
    """Lee los clientes desde SQLite."""
    return db_list_customers(app.state.db_path)


def _find_customer(name: str):
    """Busca un cliente por nombre exacto en SQLite."""
    return db_find_customer_by_name(app.state.db_path, name)


def _is_duplicate_name_error(exc: sqlite3.IntegrityError, table: str) -> bool:
    """True solo si SQLite rechazo la unicidad de name_key (no otros IntegrityError)."""
    message = str(exc)
    return message.startswith("UNIQUE constraint failed:") and (
        f"{table}.name_key" in message or f"idx_{table}_name_key" in message
    )


def get_current_user(authorization: str | None = Header(default=None)) -> str:
    """Valida 'Authorization: Bearer <token>' (sin distinguir mayusculas) y devuelve el usuario."""
    challenge = {"WWW-Authenticate": "Bearer"}
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="not authenticated",
            headers=challenge,
        )
    parts = authorization.strip().split()
    if len(parts) != 2 or parts[0].casefold() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="not authenticated",
            headers=challenge,
        )
    try:
        return verify_token(parts[1], app.state.auth_secret)
    except ValueError as exc:
        detail = "token expired" if str(exc) == "expired token" else "invalid token"
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=detail,
            headers=challenge,
        ) from exc


class AuthCredentials(BaseModel):
    """Forma del cuerpo JSON para registro y login."""

    model_config = ConfigDict(str_strip_whitespace=True)

    username: str = Field(min_length=1)
    password: str = Field(min_length=1)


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


@app.post("/auth/register", status_code=status.HTTP_201_CREATED)
def register(credentials: AuthCredentials) -> dict:
    """Crea un usuario con contraseña hasheada y devuelve sus datos publicos."""
    try:
        return db_create_user(
            app.state.db_path, credentials.username, credentials.password
        )
    except ValueError as exc:
        if str(exc) != "username already exists":
            raise
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="username already exists",
        ) from exc


@app.post("/auth/login")
def login(credentials: AuthCredentials) -> dict:
    """Valida credenciales y devuelve un token Bearer firmado."""
    try:
        user = db_authenticate_user(
            app.state.db_path, credentials.username, credentials.password
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid credentials",
        ) from exc
    token = create_token(user["username"], app.state.auth_secret)
    return {"access_token": token, "token_type": "bearer"}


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


@app.post("/prices", status_code=status.HTTP_201_CREATED, dependencies=[Depends(get_current_user)])
def create_price(item: PriceItemCreate) -> dict:
    """Crea un item con el core, lo guarda en SQLite y devuelve el item creado."""
    new_item = create_price_item(item.name, item.unit_price, item.unit)
    try:
        db_insert_price(app.state.db_path, new_item)
    except sqlite3.IntegrityError as exc:
        if not _is_duplicate_name_error(exc, "prices"):
            raise
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="price item already exists",
        ) from exc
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
    customer = _find_customer(name)
    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="customer not found",
        )
    return customer


@app.post("/customers", status_code=status.HTTP_201_CREATED, dependencies=[Depends(get_current_user)])
def create_customer_endpoint(customer: CustomerCreate) -> dict:
    """Crea un cliente con el core, lo guarda en SQLite y devuelve el cliente creado."""
    new_customer = create_customer(
        customer.name,
        customer.phone,
        customer.email,
        customer.address,
    )
    try:
        db_insert_customer(app.state.db_path, new_customer)
    except sqlite3.IntegrityError as exc:
        if not _is_duplicate_name_error(exc, "customers"):
            raise
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="customer already exists",
        ) from exc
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
    return db_list_quotes(app.state.db_path)


@app.get("/quotes/history")
def get_quote_history(
    customer: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[dict]:
    """Devuelve el historial resumido (mas reciente primero), con filtro y paginacion."""
    return db_list_quote_history(app.state.db_path, customer, limit, offset)


@app.get("/quotes/{quote_number}")
def get_quote_detail(quote_number: int) -> dict:
    """Devuelve el detalle completo de un presupuesto, o 404 si no existe."""
    if quote_number < 1:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="quote not found",
        )
    quote = db_get_quote_by_number(app.state.db_path, quote_number)
    if quote is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="quote not found",
        )
    return quote


@app.post("/quotes", status_code=status.HTTP_201_CREATED)
def create_quote_endpoint(
    payload: QuoteCreate,
    current_user: str = Depends(get_current_user),
) -> dict:
    """Calcula un presupuesto con el core, lo guarda en SQLite y lo devuelve."""
    customer = _find_customer(payload.customer_name)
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
    return db_insert_quote(app.state.db_path, prepared, created_by=current_user)


@app.get("/quotes/{quote_number}/pdf")
def get_quote_pdf(quote_number: int) -> FileResponse:
    """Genera y devuelve el PDF publico de un presupuesto guardado (1-based)."""
    if quote_number < 1:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="quote not found",
        )

    quote_data = db_get_quote(app.state.db_path, quote_number)
    if quote_data is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="quote not found",
        )

    quote = restore_quote_from_json(quote_data)
    view = customer_view(quote)
    output_path = app.state.pdf_output_dir / f"quote-{quote_number}.pdf"
    export_quote_pdf(view, output_path)
    return FileResponse(output_path, media_type="application/pdf", filename=output_path.name)
