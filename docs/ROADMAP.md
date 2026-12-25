# Project Roadmap — `trade-quote-backend`

This is the source of truth for the project plan. Read this file first in any new session, then check `git status` and `README.md` to see which stage we are actually on. Anything from earlier chats is superseded by what is written here.

- **Phase 1 — Core engine:** completed (Stages 1-5). This is the working business logic.
- **Phase 2 — From core to web:** in progress. Route A (testing + end-to-end demo) and B1-B3 (JSON persistence) are complete; Route C (API) has started with C1.

## Learning rules

1. **Explain before acting.** Before installing a package or writing code, explain what it is, where it comes from, and propose the structure (files and purpose) in plain language. Wait for the owner's questions and explicit approval before continuing.
2. **One function at a time.** Never build the whole app in one go. Introduce one function, write it, test it, commit it, then stop and wait.
3. **Interactive pacing.** Show the roadmap first, then only Function #1. Wait for the user to write it, run it, or ask questions before Function #2.
4. **Explain the grammar.** For every function, cover its inputs (parameters), its internal logic, and its `return` value in plain, practical terms.
5. **Beginner-friendly data first.** Use dictionaries, lists, and simple functions before any external library. PDF generation comes last.
6. **Test every function before committing.** All modules use `pytest` in `tests/`.
7. **Git history is the learning evidence.** One clear commit per function. Stage only the files changed for that function, then push.
8. **Keep `README.md` clean.** High-level overview plus stage checkboxes only. Detailed plans belong in this file.
9. **A function must `return`, not `print`.** `print` only writes to the screen; `return` hands a value back to the caller.
10. **Don't validate too early.** Checks such as "price cannot be negative" are added in Stage 3 with the calculator, not in Stage 1.

See `AGENTS.md` for the operational version of rule 1 that assistants follow at the start of every session.

## Repository layout

Target structure, with the stage each file appears in:

```
trade-quote-backend/
├── README.md                  # setup: high-level overview + stage checkboxes
├── AGENTS.md                  # Phase 2: agent working agreement
├── .gitignore                 # setup: ignore __pycache__/, output/, etc.
├── requirements.txt           # Stage 5: external PDF dependency
├── requirements-dev.txt       # Phase 2: pytest for development
├── docs/
│   └── ROADMAP.md             # this file
├── price_library.py           # Stage 1
├── customers.py               # Stage 2
├── calculator.py              # Stage 3
├── quote.py                   # Stage 4
├── pdf_export.py              # Stage 5 (new file added then)
├── main.py                    # Phase 2: end-to-end console demo
├── storage.py                 # Phase 2 (Route B): JSON save/load helpers
├── quote_storage.py           # Phase 2 (Route B3): JSON save/load for quotes
├── api.py                     # Phase 2 (Route C1): FastAPI app
├── tests/
│   ├── test_price_library.py  # Stage 1
│   ├── test_customers.py      # Stage 2
│   ├── test_calculator.py     # Stage 3
│   ├── test_quote.py          # Stage 4
│   ├── test_pdf_export.py     # Stage 5
│   ├── test_main.py           # Phase 2: demo smoke test
│   ├── test_storage.py        # Phase 2 (Route B): JSON persistence
│   ├── test_customers_storage.py  # Phase 2 (Route B2): customers round trip
│   ├── test_quote_storage.py  # Phase 2 (Route B3): quotes round trip
│   └── test_api.py            # Phase 2 (Route C1): health endpoint
└── output/                    # Stage 5: generated PDFs, ignored by Git
```

Currently created: `price_library.py`, `customers.py`, `calculator.py`, `quote.py`, `pdf_export.py`, `main.py`, `storage.py`, `quote_storage.py` and `api.py`. The five stages are complete. Phase 2 has started: all five core modules' checks live in `tests/` and run with `pytest`, `main.py` runs the full flow end to end (Route A complete), `storage.py` saves and loads JSON, verified for price libraries, customers and quotes (Routes B1, B2 and B3 done), and `api.py` exposes a minimal FastAPI health endpoint (Route C1 done). Empty folders are not created ahead of time because Git does not track them.

## Data structures

All items are plain dictionaries so they are easy to inspect, print, and test.

**Price item — Stage 1 (done)**

```python
{"name": "Tiling", "unit_price": 123, "unit": "m2"}
```

**Customer — Stage 2 (done)**

```python
{
    "name": "Jane Doe",
    "phone": "555-0100",
    "email": "jane@example.com",
    "address": "123 Main Street",
}
```

**Quote line — Stage 3 (done)**

A price item plus a measured quantity and its calculated subtotal.

```python
{"name": "Tiling", "unit": "m2", "quantity": 15, "subtotal": 1845}
```

**Quote — Stage 4 (done)**

```python
{
    "customer": {"name": "Jane Doe", "phone": "555-0100", "email": "jane@example.com"},
    "lines": [{"name": "Tiling", "unit": "m2", "quantity": 15, "subtotal": 1845}],
    "total": 1845,
}
```

**Customer view — Stage 4 (done)**

A version of the quote safe to show or print: final prices and totals only, without internal costs or margins.

```python
{
    "customer": {"name": "Jane Doe", "phone": "555-0100", "email": "jane@example.com"},
    "lines": [{"name": "Tiling", "unit": "m2", "quantity": 15, "subtotal": 1845}],
    "total": 1845,
}
```

`customer_view` rebuilds each line from a whitelist of keys, so internal fields such as `unit_cost`, `margin` or `internal_notes` never reach the customer.

**Money note:** Stage 1 stores plain numbers because it only packages data. Careful decimal handling is introduced in Stage 3, when we actually multiply and add money.

## Phase 1 — Core engine (completed)

These stages built the business core. They stay here as the record of what was done and why.

### Stage 1 — Price library (`price_library.py`)

The tradesperson's reusable list of work items.

| Function | Inputs | Output | Status |
|---|---|---|---|
| `create_price_item(name, unit_price, unit)` | item name, price per unit, unit of measurement | price-item dictionary | done |
| `add_item(items, item)` | list of items, one item | updated list | done |
| `quote_line_total(item, quantity)` | price item, quantity | subtotal number (early preview of Stage 3) | done |
| `find_item_by_name(items, name)` | list of items, name to look for | matching dictionary or `None` | done |

**Function 1 spec**

- Signature: `create_price_item(name, unit_price, unit)`
- Parameters: `name` (text, e.g. `"Tiling"`), `unit_price` (number, e.g. `123`), `unit` (text, e.g. `"m2"`, `"hour"`, `"piece"`)
- Logic: create an empty dictionary → add keys `name`, `unit_price`, `unit` → return it
- Return: `{"name": "Tiling", "unit_price": 123, "unit": "m2"}`
- No printing, no saving, no math

Checks to run with `python price_library.py`:

```python
item = create_price_item("Tiling", 123, "m2")
assert isinstance(item, dict)
assert item == {"name": "Tiling", "unit_price": 123, "unit": "m2"}
assert create_price_item("Concreting", 250, "m2")["unit_price"] == 250
print("All checks passed")
```

Commit: `feat(price-library): add create_price_item`

### Stage 2 — Customer directory (`customers.py`)

Save customers and reuse one when starting a quote.

| Function | Inputs | Output | Status |
|---|---|---|---|
| `create_customer(name, phone, email, address)` | contact details | customer dictionary | done |
| `add_customer(customers, customer)` | list of customers, one customer | updated list | done |
| `find_customer_by_name(customers, name)` | list of customers, name | matching dictionary or `None` | done |

Commit pattern: `feat(customers): add <function_name>`

### Stage 3 — Quote calculator (`calculator.py`)

Connect a saved item to a measurement.

| Function | Inputs | Output | Status |
|---|---|---|---|
| `calculate_line(item, quantity)` | price item, measured quantity | quote line with subtotal | done |
| `calculate_total(lines)` | list of quote lines | project total | done |

Rules to add here: reject negative quantity or negative unit price with `ValueError`; handle money carefully with `Decimal` instead of plain floats. Tests cover zero, discount/rounding, and invalid inputs.

Commit pattern: `feat(calculator): add <function_name>`

### Stage 4 — Quote assembly (`quote.py`)

Combine customer + selected lines + totals into one quote, and prepare the customer-facing version.

| Function | Inputs | Output | Status |
|---|---|---|---|
| `build_quote(customer, lines, total)` | customer, calculated lines, total | quote dictionary | done |
| `customer_view(quote)` | full quote | public dictionary without internal fields | done |

Commit pattern: `feat(quote): add <function_name>`

### Stage 5 — PDF export and portfolio polish

New file `pdf_export.py`; generated files go in `output/`, which is gitignored.

| Function | Inputs | Output | Status |
|---|---|---|---|
| `export_quote_pdf(customer_view, path)` | customer-facing quote, output path | generated PDF file | done |

This stage introduced the external PDF library `fpdf2`, pinned in `requirements.txt`. The exporter renders the customer view, never the internal quote. Generated files go in `output/`, which is gitignored.

Commit pattern: `feat(pdf): add export_quote_pdf`

## Phase 2 — From core to web (in progress)

Goal: reuse the existing core engine step by step until it becomes a complete web product. The core stays the source of truth; the web layers use it.

### Current position

- [x] Core business logic
- [x] Local PDF generation
- [~] Validation (partial: negative quantity/price in calculator)
- [x] Automated tests (`pytest`: all core modules migrated)
- [x] End-to-end console demo (`main.py`)
- [x] Persistence / database (SQLite: prices, customers and quotes in `data/app.db`)
- [x] HTTP API (C1-C6 done: health, prices, customers, quotes, PDF, validation/errors)
- [x] Web UI
- [ ] Authentication / users
- [ ] Deployment

### Web product map

```text
[ Browser / user ]
        |
        v
[ Frontend / screens ]    forms, tables, buttons
        |  HTTP
        v
[ Backend / API ]         routes, validation, responses
        |
        +--> [ Core engine ]  <- already built
        |
        +--> [ Database ]     prices, customers, quotes
        |
        +--> [ Files ]        generated PDFs
```

### Route A — Consolidate the core (complete)
- [x] A1. Set up `pytest` and move `price_library` checks to `tests/`
- [x] A2. Move `customers` checks to tests
- [x] A3. Move `calculator` checks to tests (including `ValueError` / `Decimal` cases)
- [x] A4. Move `quote` checks to tests
- [x] A5. Add `pdf_export` test (temporary output file)
- [x] A6. Add a small end-to-end console demo (`main.py`)

### Route B — Persistence
- [x] B1. Save/load price library as JSON
- [x] B2. Save/load customers as JSON
- [x] B3. Save/load quotes as JSON
- [x] B4. Migrate to SQLite (`database.py` + API/tests using `data/app.db`)

#### B3 — Save/load quotes as JSON (done)

| Function | Inputs | Output | Status |
|---|---|---|---|
| `save_quote(quote, path)` | quote dictionary, output path | `str(path)` | done |
| `load_quote(path)` | input path | quote dictionary with `Decimal` amounts | done |

**Cómo funciona:** `storage.py` es genérico y no sabe de `Decimal`. `quote_storage.py` convierte los campos de dinero (`total` a nivel de presupuesto; `subtotal`, `unit_cost`, `margin` dentro de cada línea) de `Decimal` a `str` antes de guardar con `save_json`, y los vuelve a `Decimal` al cargar con `load_json`. Esto evita pasar por `float` y perder exactitud en los importes. Los campos que no son de dinero se copian tal cual (por ejemplo `internal_notes`), así no se pierde información.

Tests: `tests/test_quote_storage.py` con 6 tests (round trip, dinero como texto, campos internos preservados, presupuesto vacío). Total de la suite: 51 passed.


### Route C — API (HTTP)
- [x] C1. Pick a framework (FastAPI/Flask) + `GET /health`
- [x] C2. Price endpoints
- [x] C3. Customer endpoints
- [x] C4. Quote calculation/creation endpoint
- [x] C5. PDF download endpoint
- [x] C6. Validation and clear errors

#### C1 — Health endpoint (done)

- **Framework:** FastAPI `0.168.1` with `uvicorn==0.58.0` (server). `httpx2==2.18.1` in dev dependencies for `fastapi.testclient.TestClient`.
- **Module:** `api.py` (root), with `app = FastAPI()` and `GET /health`.
- **Response:** `200` with `{"status": "ok"}`.
- **Test:** `tests/test_api.py` uses `TestClient` (no real server needed). Total suite after C1: 52 passed.

#### C2 — Price endpoints (done)

| Endpoint | Response | Core / persistence used |
|---|---|---|
| `GET /prices` | `200` + list (empty when no file) | `storage.load_json` via `_load_prices()` |
| `GET /prices/{name}` | `200` + item, or `404` | `price_library.find_item_by_name` |
| `POST /prices` | `201` + created item | `create_price_item`, `add_item`, `storage.save_json` |

- **Model:** `PriceItemCreate` (Pydantic) validates `name: str`, `unit_price: float`, `unit: str`; invalid bodies get automatic `422`.
- **Path:** `app.state.prices_path` defaults to `data/prices.json` (gitignored). The `client` fixture in `tests/test_api.py` swaps it for `tmp_path`, so tests never write real files.
- **Concept:** the API delegates to the core; it does not reimplement business logic. This is the first real connection between the web layer, the core engine and JSON persistence.
- **Visual map:** `docs/mapa-conceptual-api.svg` (linked from README).
- **Tests:** 7 in `tests/test_api.py`; total suite after C2: 58 passed.

#### C3 — Customer endpoints (done)

| Endpoint | Response | Core / persistence used |
|---|---|---|
| `GET /customers` | `200` + list (empty when no file) | `storage.load_json` via `_load_customers()` |
| `GET /customers/{name}` | `200` + customer, or `404` | `customers.find_customer_by_name` |
| `POST /customers` | `201` + created customer | `create_customer`, `add_customer`, `storage.save_json` |

- **Model:** `CustomerCreate` (Pydantic) validates `name`, `phone`, `email`, `address`.
- **Path:** `app.state.customers_path` defaults to `data/customers.json` (gitignored). The `client` fixture resets both `prices_path` and `customers_path` to `tmp_path`.
- **Pattern:** same as C2 — thin API layer, core holds business logic, storage holds JSON.
- **Visual map:** `docs/mapa-conceptual-api.svg` updated to C1-C4.
- **Tests:** 6 new in `tests/test_api.py` (13 total for API); total suite after C3: 64 passed.

#### C4 — Quote calculation/creation endpoint (done)

| Endpoint | Response | Core / persistence used |
|---|---|---|
| `GET /quotes` | `200` + list (empty when no file) | `storage.load_json` via `_load_quotes()` |
| `POST /quotes` | `201` + created quote | `find_customer_by_name`, `find_item_by_name`, `calculate_line`, `calculate_total`, `build_quote`, `prepare_quote_for_json`, `save_json` |

- **Input model:** `QuoteCreate` with `customer_name` and `items[{name, quantity}]`.
- **Money in JSON:** totals/subtotals are stored and returned as **strings** (`"1904.97"`) for decimal precision (consistent with B3). Conversion centralized in `quote_storage.prepare_quote_for_json` / `restore_quote_from_json`.
- **Errors:** missing customer or price item → `404`; calculator `ValueError` (e.g. negative quantity) → `400` with clear detail.
- **Persistence:** `app.state.quotes_path` defaults to `data/quotes.json` (gitignored); fixture isolates it with `tmp_path`.
- **Tests:** 6 new in `tests/test_api.py` (19 total for API) + 2 wrapper tests in `tests/test_quote_storage.py`; total suite after C4: 72 passed.

#### C5 — PDF download endpoint (done)

| Endpoint | Response | Core / persistence used |
|---|---|---|
| `GET /quotes/{quote_number}/pdf` | `200` + PDF file, or `404` | `_load_quotes`, `restore_quote_from_json`, `quote.customer_view`, `pdf_export.export_quote_pdf` |

- **Quote selection:** `quote_number` is 1-based; values `<= 0` or out of range return `404` (no negative Python indexing).
- **Pipeline:** restore JSON money strings to `Decimal` → build public `customer_view` (hides internal fields) → export PDF → return `FileResponse`.
- **Output:** default `app.state.pdf_output_dir = output/quotes/`; tests override with `tmp_path`.
- **Tests:** 3 in `tests/test_api.py` (PDF response, missing/zero 404, smoke check with internal fields present); total suite after C5: 75 passed.

#### C6 — Validation and clear errors (done)

- **Input normalization:** Pydantic models use `str_strip_whitespace=True`.
- **Input rules:** non-empty names/fields, `unit_price > 0`, `quantity > 0`, quote `items` not empty.
- **Duplicates:** duplicate price/customer names return `409` (normalized, case-insensitive check in API).
- **Error contract:** Pydantic validation → `422`; missing resources → `404`; domain `ValueError` from calculator → `400` safety net; malformed JSON/unexpected errors use FastAPI defaults.
- **Tests:** 7 new validation/duplicate tests (plus 1 updated quantity-negative expectation to 422); total suite: 83 passed.

### Route D — Web UI
- [x] D1. Minimal screen connected to the core/API
- [x] D2. Prices screen
- [x] D3. Customers screen
- [x] D4. New quote screen
- [x] D5. Quote detail + PDF download

#### D1 — Minimal screen connected to the core/API (done)

- **UI:** `static/index.html` + `static/styles.css` + `static/app.js` (no frameworks, plain JS `fetch`).
- **Served by FastAPI:** `GET /` returns the HTML page; `/static` mounts the assets via `StaticFiles` (no API route collisions).
- **Features:** health status (`GET /health`), list/create prices (`GET/POST /prices`), list/create customers (`GET/POST /customers`).
- **Errors:** UI shows API errors clearly, including Pydantic `422` detail arrays and `400/404/409` string details.
- **Tests:** 2 new API tests (`GET /` 200 HTML, static assets 200); total suite: 85 passed.

#### D2 — Prices screen (done)

- **UI:** dedicated `static/prices.html` + `static/prices.js`; home (`static/index.html`) keeps health/customers and links to prices.
- **Features:** list prices (`GET /prices`), create price (`POST /prices`), find price by exact name (`GET /prices/{name}`) with visible result/error.
- **Errors:** reuses the same UI error handling (Pydantic `422` detail arrays and `400/404/409` string details); 404 search error does not overwrite the prices table.
- **Scope note:** JS helpers are duplicated in `prices.js` (no bundler/shared module yet) to keep D2 small.
- **Tests:** 2 new API smoke tests (`GET /static/prices.html`, `GET /static/prices.js`); total suite: 87 passed.

#### D3 — Customers screen (done)

- **UI:** dedicated `static/customers.html` + `static/customers.js`; home (`static/index.html`) keeps health/navigation and links to prices/customers.
- **Features:** list customers (`GET /customers`), create customer (`POST /customers`), find customer by exact name (`GET /customers/{name}`) with visible result/error.
- **Errors:** reuses the same UI error handling (Pydantic `422` detail arrays and `400/404/409` string details); 404 search error does not overwrite the customers table.
- **Scope note:** JS helpers remain duplicated per screen (no bundler/shared module yet) to keep D3 small.
- **Tests:** 2 new API smoke tests (`GET /static/customers.html`, `GET /static/customers.js`); total suite: 89 passed.

#### D4 — New quote screen (done)

- **UI:** dedicated `static/quotes-new.html` + `static/quotes-new.js`; navigation updated across screens.
- **Features:** loads customers/prices (`GET /customers`, `GET /prices`), lets user pick a customer and add/remove item lines, submits `POST /quotes`, and shows the created quote (customer, lines, total).
- **Errors:** reuses the same UI error handling (Pydantic `422` detail arrays and `400/404/409` string details).
- **Scope note:** no quote history/detail/PDF UI yet (D5); JS helpers remain duplicated per screen (no bundler/shared module yet).
- **Tests:** 2 new API smoke tests (`GET /static/quotes-new.html`, `GET /static/quotes-new.js`); total suite: 91 passed.

#### D5 — Quote detail + PDF download (done)

#### B4 — Migrate to SQLite (done)

- **Module:** `database.py` (SQLite, stdlib `sqlite3`) with `init_db()` and table schema.
- **DB path:** `app.state.db_path` defaults to `data/app.db` (gitignored via `data/`).
- **Tables:** `prices`, `customers`, `quotes`, `quote_lines` (quote lines stored relationally; money fields stored as TEXT).
- **Migration pattern (small steps):** B4.1 DB setup -> B4.2 prices endpoints -> B4.3 customers endpoints -> B4.4 quotes endpoints + PDF.
- **API:** endpoints keep the same contracts; persistence switched from JSON files to SQLite.
- **Transactions:** `insert_quote()` saves quote + lines in one DB transaction (`with get_connection(...)`).
- **Tests:** DB unit tests in `tests/test_database.py`; API tests use a temporary SQLite DB (`tmp_path`). Total suite after B4: 102 passed.


- **UI:** dedicated `static/quotes.html` + `static/quotes.js`; navigation updated across screens.
- **Features:** lists saved quotes (`GET /quotes`), shows selected quote detail (customer/lines/total), and provides PDF download via existing endpoint (`GET /quotes/{quote_number}/pdf`).
- **Quote number:** uses explicit numeric field when present (`quote_number`/`number`/`id`); otherwise falls back to 1-based list index (same as API).
- **Safety:** PDF link is hidden/disabled when no valid quote is selected; invalid selection shows an error.
- **Scope note:** no backend contract/core changes; JS helpers remain duplicated per screen (no bundler/shared module yet).
- **Tests:** 2 new API smoke tests (`GET /static/quotes.html`, `GET /static/quotes.js`); total suite: 93 passed after D5 (now 102 after B4 DB migration tests).

### Route E — Product
- [x] E1. Harden SQLite database
- [x] E2. Authentication/users (E2.1-E2.3b done)
- [x] E3. Quote history (E3.1-E3.3a done)
- [ ] E4. Deployment

#### E1 — Harden SQLite (done)

- [x] E1.1. Schema versioning (`PRAGMA user_version`, `SCHEMA_VERSION = 1`, atomic v0->v1 migration idempotent across repeated runs, preserving existing `data/app.db` data).
- [x] E1.2. Case-insensitive uniqueness: `name_key TEXT` (`strip().casefold()`) in `prices` and `customers`, unique indexes `idx_prices_name_key` / `idx_customers_name_key`, atomic v1->v2 migration with rollback on duplicate names, `insert_price`/`insert_customer` write `name_key`, and `api.py` maps only `name_key` uniqueness violations to `409`.
- [x] E1.3. Cleanup: removed the redundant `_name_exists` API pre-check so SQLite is the single source of truth for duplicates, guarded `except sqlite3.IntegrityError` with `_is_duplicate_name_error` so NOT NULL/FK errors are not masked as `409`, and refreshed README/roadmap.

Key files: `database.py` (`init_db`, `_migrate_to_v2`, `_normalize_name`, inserts), `api.py` (`_is_duplicate_name_error`, `create_price`, `create_customer_endpoint`), `tests/test_database.py`, `tests/test_api.py`. Total suite after E1.3: 112 passed.

#### E2 — Authentication/users (done)
- [x] E2.1. Users table + password hashing.
- [x] E2.2. HMAC-SHA256 bearer tokens + `/auth/register` and `/auth/login`.
- [x] E2.3. Protect write endpoints with `Authorization: Bearer` (GETs public for now).
- [x] E2.3b. Minimal UI login/logout + shared `Authorization` helper (`sessionStorage`).

**E2.1 details:** migration v2 -> v3 adds `users (id, username, password_hash, created_at)` with `idx_users_username` unique index (`SCHEMA_VERSION = 3`, atomic, idempotent, preserves data). New `auth.py` uses stdlib PBKDF2/SHA-256 with random per-user salt and `hmac.compare_digest`; `create_user` rejects duplicates with `ValueError("username already exists")` and `authenticate_user` rejects invalid logins with `ValueError("invalid credentials")`, never returning `password_hash`. No HTTP contract change: 112 prior tests stay green + 9 new tests in `tests/test_auth.py` and `tests/test_database.py`. Total suite: 121 passed.

**E2.2 details:** new `tokens.py` (stdlib only) creates `'<payload_b64url>.<firma_b64url>'` with `{"sub": username, "exp": epoch}` signed via HMAC-SHA256 (`create_token`, default TTL 3600 s). `verify_token` checks signature with `hmac.compare_digest`, requires a `dict` payload with non-empty string `sub` and finite numeric `exp` (rejecting `bool`/`nan`/`inf`), then checks expiration. `api.py` reads `TRADE_QUOTE_SECRET` at startup or generates an ephemeral random secret in development (`app.state.auth_secret`, no hardcoded secret), and exposes `POST /auth/register` (`201`, duplicate `409`) and `POST /auth/login` (`200` + bearer token, invalid `401`). Existing endpoints untouched: 121 prior tests stay green + 21 new tests in `tests/test_tokens.py` and `tests/test_api.py`. Total suite: 142 passed.

**E2.3 details:** `get_current_user` in `api.py` parses `Authorization` tolerantly (`strip().split()`, case-insensitive `bearer`, `WWW-Authenticate: Bearer` on all 401s) and maps `verify_token` failures to `401 not authenticated` / `401 token expired` / `401 invalid token`. Applied via `dependencies=[Depends(get_current_user)]` to `POST /prices`, `POST /customers` and `POST /quotes`; `POST /auth/register`, `POST /auth/login` and every `GET` (including PDF) stay public. The `client` fixture injects a valid bearer token so existing tests stay green + 9 new auth/protection tests in `tests/test_api.py`. Total suite: 151 passed.

**E2.3b details:** new `static/auth.js` loads before page scripts in all 5 HTML screens and provides `getAuthToken`/`setAuthToken`/`clearAuthToken` (`sessionStorage`, key `tradeQuoteToken`), `authRequest` (merges caller headers without overwriting `Content-Type`, adds `Authorization: Bearer` on `POST` only), `handleUnauthorized` (on `401` clears token and shows a message without reloading or clearing forms), and `initAuthBar` (login/logout + status). All 5 page JS files now call `authRequest` instead of `fetch`, attach `error.status = response.status`, and the 3 write-form submit handlers call `handleUnauthorized(err)` before showing the error. 14 new smoke tests in `tests/test_api.py`. Total suite: 165 passed.

#### E3 — Quote history (done)
- [x] E3.1. Traceability in SQLite: `created_at` + `created_by` on `quotes`, `list_quote_history`.
- [x] E3.2. History/detail endpoints (`GET /quotes/history`, `GET /quotes/{quote_number}`).
- [x] E3.3a. History UI (date/author, newest first, customer filter, detail via `/quotes/{n}`).
- [ ] E3.3b. (Optional) History pagination (Prev/Next).

**E3.1 details:** migration v3 -> v4 (`SCHEMA_VERSION = 4`, atomic, idempotent, preserves data) adds `created_at TEXT NOT NULL` (ISO-8601 UTC, backfilled on existing rows) and `created_by TEXT` (nullable for legacy rows) to `quotes`, plus `idx_quotes_created_at` on `(created_at, id)`. `insert_quote` accepts optional `created_at`/`created_by` and defaults `created_at` to the current UTC instant without changing the returned quote dict; `insert_quote`, `list_quotes` and `get_quote` keep their existing shape. New `list_quote_history(db_path)` returns `{quote_number, customer_name, total, created_at, created_by}` ordered `created_at DESC, id DESC`. 4 new tests in `tests/test_database.py`; total suite: 169 passed.

**E3.2 details:** `list_quote_history` gains literal case-insensitive `customer` filtering (`instr(lower(customer_name), lower(?))`) and `limit`/`offset` pagination (`LIMIT -1` when only offset is given). New `get_quote_by_number` shares `_fetch_quote` with `get_quote` and adds `quote_number`, `created_at`, `created_by` without changing `get_quote`. `api.py` exposes `GET /quotes/history` (declared before the dynamic route; `limit=50` default, `1..200`, `offset>=0`, `422` on invalid params), `GET /quotes/{quote_number}` (`404` for missing or `< 1`), and records `created_by` from the bearer user on `POST /quotes` with no HTTP contract change. 13 new tests (4 DB, 9 API); total suite: 182 passed.

**E3.3a details:** `static/quotes.html` adds a customer filter form and `Created`/`Created by` columns (`colspan="6"`). `static/quotes.js` loads from `GET /quotes/history?limit=50` (omits `customer` when trimmed-empty; **Clear** resets the input and reloads), renders formatted `created_at` with `—` for legacy `created_by`, and loads detail via `GET /quotes/{n}` (clears previous PDF before fetch; enables PDF only on success; 401 handled without reload/clearing the filter). 2 smoke tests updated in `tests/test_api.py`. Total suite: 182 passed.

**Recommended order (updated):** A1-A6 -> B1-B3 -> C1-C6 -> D1-D5 -> B4 -> E1 -> E2-E4.

Route A is complete, B1-B3 are done (JSON learning path), B4 is done (SQLite persistence for prices/customers/quotes), C1-C6 are done (health, prices, customers, quotes, PDF download, validation/errors), D1-D5 are done (home/health + prices/customers/new-quote/quotes screens), E1 is done (schema versioning and case-insensitive uniqueness), E2 (E2.1-E2.3b) is done (users, PBKDF2, HMAC tokens, auth endpoints, protected writes and minimal UI login), and E3 (E3.1-E3.3a) is done (traceability, history/detail endpoints and history UI). Next step is E4 (deployment); E3.3b pagination remains optional.

## Git habits

- Check where you are: `git status`
- Stage only the file for the current function: `git add price_library.py`
- Save the snapshot: `git commit -m "feat(price-library): add create_price_item"`
- Upload: `git push`
- Docs-only changes use `docs: ...` messages, for example `docs: add stage-by-stage roadmap`
- After pushing, refresh the GitHub page to confirm the files arrived
