# Presupuestador (Trade Quote Backend)

**Presupuestador** is a quoting tool built for carpenters, electricians, plumbers, and tilers. It was born out of my previous work in trades, where putting together quotes meant constantly rewriting spreadsheets or rebuilding PDFs every time prices, timelines, or rates changed.

With **Presupuestador**, you can:
- Maintain a reusable **price library** and update rates in one place instead of editing them one by one.
- Assemble accurate **quotes and customer-facing PDFs** much faster using pre-configured items and client records.
- *(Planned)* Lean on **Tito**, a chatbot assistant designed to help generate a quick initial estimate—giving clients an early ballpark of prices, timelines, and scope before finalizing a formal quote.

Built incrementally as a learning portfolio project.

See [docs/ROADMAP.md](docs/ROADMAP.md) for the full learning history and next steps.

## Where we are

- **Phase 1 — Core engine: done.** Stages 1-5 built the working business logic: price items, customers, line and total calculation, quote assembly, customer view and PDF export.
- **Phase 2 — From core to web: in progress.** Route A is complete: every core module is tested from `tests/` with `pytest`, and `main.py` runs the full flow end to end. Route B (B1-B3) is done for JSON learning, and B4 migrated persistence to SQLite (`data/app.db`). Route C (C1-C6) is done: `api.py` exposes a FastAPI app with health, price, customer, quote, and PDF endpoints, plus input validation and clear errors. Route D1-D5 add minimal static web screens (`static/`) served by FastAPI (home/health, prices, customers, new quote, quotes detail/PDF). Route E1 hardened SQLite: schema versioning (`PRAGMA user_version`, v2) and case-insensitive uniqueness via `name_key`. Route E2 added users, PBKDF2 password hashing, HMAC bearer tokens, protected write endpoints and a minimal UI login/logout. The full path is mapped in [docs/plan-sitio-web.md](docs/plan-sitio-web.md).
- **Next step:** Route E3.3 — quote history UI (date/author, newest first, customer filter), then deployment (E4).

## Status
- [x] Project setup
- [x] Stage 1: price library
- [x] Stage 2: customer directory
- [x] Stage 3: quote calculator
- [x] Stage 4: quote assembly
- [x] Stage 5: PDF export
- [x] Route A: core tests + end-to-end demo
- [x] Route B: JSON persistence (B1-B3) + SQLite migration (B4)
- [x] Route C: FastAPI endpoints and validation (C1-C6)
- [x] Route D: static web screens (D1-D5)
- [x] Route E1: SQLite schema versioning and uniqueness (E1.1-E1.3)
- [x] Route E2: authentication/users (E2.1-E2.3b done)
- [~] Route E3: quote history (E3.1-E3.2 done; UI pending E3.3)

## Scope

**Now:** core Python engine — price library, customer directory, quote calculator, quote assembly, customer-facing PDF export, end-to-end console demo, FastAPI API, and minimal static web screens (D1 home/health, D2 prices, D3 customers, D4 new quote, D5 quotes detail/PDF).

**Not yet:** quote history endpoints/UI or deployment.

This core is designed to be reused later by an API and a web UI.

## How it fits together

1. `price_library.py` — reusable price items.
2. `customers.py` — customer directory.
3. `calculator.py` — quote lines and project total.
4. `quote.py` — internal quote and customer-facing view.
5. `pdf_export.py` — customer-facing PDF.
6. `main.py` — end-to-end demo that uses all of them.
7. `storage.py` — generic JSON save/load helpers (learning/legacy module).
8. `quote_storage.py` — quote/Decimal-to-text conversion helpers (used for money-as-text API contracts).
9. `database.py` — SQLite persistence (`data/app.db`): schema init and CRUD for prices, customers, and quotes, plus `list_quote_history`.
10. `api.py` — FastAPI app: health, price, customer, quote, and PDF endpoints built on the core and SQLite persistence.
11. `static/` — minimal web screens (HTML/CSS/JS) served by FastAPI: home/health (`index.html`), prices (`prices.html`), customers (`customers.html`), new quote (`quotes-new.html`), and quotes (`quotes.html`).
12. `auth.py` — user creation and password verification with stdlib PBKDF2 (`hash_password`, `verify_password`, `create_user`, `authenticate_user`).
13. `tokens.py` — signed HMAC-SHA256 bearer tokens (`create_token`, `verify_token`).
14. `static/auth.js` — shared UI auth helper (`sessionStorage` token, `authRequest`, login/logout bar, 401 handling).

## Install

```powershell
python -m pip install -r requirements.txt
```

Runtime dependencies: `fpdf2` (PDF generation), `fastapi` (API framework), and `uvicorn` (ASGI server).

For development and tests:

```powershell
python -m pip install -r requirements-dev.txt
```

## How to run

```powershell
python main.py
```

This runs the full flow with sample data and writes `output/quote.pdf`.

To run the API and the minimal web screen:

```powershell
python -m uvicorn api:app --port 8000
```

Then open [http://127.0.0.1:8000/](http://127.0.0.1:8000/). The home screen shows API health and navigation. The prices screen (`/static/prices.html`) lists/creates prices and finds a price by name. The customers screen (`/static/customers.html`) lists/creates customers and finds a customer by name. The new quote screen (`/static/quotes-new.html`) creates a quote. The quotes screen (`/static/quotes.html`) lists saved quotes, shows detail, and downloads the public PDF. The UI displays API errors clearly (400/404/409/422). Sign in with a registered user (`POST /auth/register`) from the header bar to create prices, customers, and quotes; the token is kept in `sessionStorage` and a `401` clears it without resetting the form or reloading the page.

Available endpoints:

| Method | Path | Result |
|---|---|---|
| `GET` | `/health` | `200` + `{"status": "ok"}` |
| `POST` | `/auth/register` | `201` + created user, or `409` if username exists |
| `POST` | `/auth/login` | `200` + `{"access_token": "...", "token_type": "bearer"}`, or `401` |
| `GET` | `/prices` | `200` + list of saved price items |
| `GET` | `/prices/{name}` | `200` + item, or `404` if missing |
| `POST` | `/prices` | `201` + created item (requires bearer token) |
| `GET` | `/customers` | `200` + list of saved customers |
| `GET` | `/customers/{name}` | `200` + customer, or `404` if missing |
| `POST` | `/customers` | `201` + created customer (requires bearer token) |
| `GET` | `/quotes` | `200` + list of saved quotes |
| `GET` | `/quotes/history` | `200` + summary ordered newest first (`customer`, `limit`, `offset`) |
| `GET` | `/quotes/{quote_number}` | `200` + quote detail with `created_at`/`created_by`, or `404` |
| `POST` | `/quotes` | `201` + created quote, money as text (requires bearer token) |
| `GET` | `/quotes/{quote_number}/pdf` | `200` + PDF file (public quote view) |

Data is stored in SQLite at `data/app.db` (ignored by Git via `data/`). The schema is versioned with `PRAGMA user_version` (`SCHEMA_VERSION = 4`); startup migrations are atomic and preserve existing data. Quotes store `created_at` (UTC ISO-8601) and `created_by`; `GET /quotes/history` returns a summary ordered newest first (filter by `customer`, paginate with `limit`/`offset`) and `GET /quotes/{quote_number}` returns the detail with metadata, without changing the existing quote dicts. The `users` table stores normalized usernames with a unique index and PBKDF2 password hashes (random per-user salt). Tokens are signed with HMAC-SHA256 using `TRADE_QUOTE_SECRET`; if unset in development, an ephemeral random secret is generated at startup (tokens become invalid on restart). `prices` and `customers` have a `name_key` column (`strip().casefold()`) with a unique index, so duplicate names are rejected case-insensitively at the DB level and returned as `409`. Money values in quotes are returned as strings (e.g. `"1904.97"`) and stored as text in SQLite to keep decimal precision.

Validation (C6): input strings are trimmed; names/units/fields cannot be empty; `unit_price > 0`; `quantity > 0`; `items` cannot be empty. Invalid input returns Pydantic `422`; duplicate price/customer names return `409`; missing customer/price/quote returns `404`; calculator/domain `ValueError` returns `400` as a safety net. Write endpoints (`POST /prices`, `/customers`, `/quotes`) require `Authorization: Bearer <token>` and return `401` (`not authenticated`, `invalid token`, or `token expired`) with `WWW-Authenticate: Bearer`; all `GET` endpoints stay public for now. Generated PDFs go to `output/quotes/` by default (also ignored by Git).

## How to test

All modules use `pytest`. From the project root:

```powershell
python -m pytest
```

Expected:

```
182 passed
```

When you run the exporter manually, generated PDFs go to `output/`, which Git ignores. Tests write to a temporary folder instead.

## Concept maps

Each completed stage gets a visual map in `docs/` to make the logic easier to review.

### Stage 1 — Price library

![Stage 1 concept map](docs/mapa-conceptual.svg)

[Open the map](docs/mapa-conceptual.svg)

### Stage 2 — Customer directory

![Stage 2 concept map](docs/mapa-conceptual-clientes.svg)

[Open the map](docs/mapa-conceptual-clientes.svg)

### Stage 3 — Quote calculator

![Stage 3 concept map](docs/mapa-conceptual-calculadora.svg)

[Open the map](docs/mapa-conceptual-calculadora.svg)

### Stage 4 — Quote assembly

![Stage 4 concept map](docs/mapa-conceptual-presupuesto.svg)

[Open the map](docs/mapa-conceptual-presupuesto.svg)

### Stage 5 — PDF export

![Stage 5 concept map](docs/mapa-conceptual-pdf.svg)

[Open the map](docs/mapa-conceptual-pdf.svg)

### Route C — API HTTP (C1-C6)

![API concept map](docs/mapa-conceptual-api.svg)

[Open the map](docs/mapa-conceptual-api.svg)