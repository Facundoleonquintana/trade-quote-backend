# Trade Quote Backend

Small, clean Python functions for a quoting tool used by carpenters,
electricians, plumbers and tilers.

Built one function at a time as a learning portfolio project.

See [docs/ROADMAP.md](docs/ROADMAP.md) for the full learning history and next steps.

## Where we are

- **Phase 1 — Core engine: done.** Stages 1-5 built the working business logic: price items, customers, line and total calculation, quote assembly, customer view and PDF export.
- **Phase 2 — From core to web: in progress.** Route A is complete: every core module is tested from `tests/` with `pytest`, and `main.py` runs the full flow end to end. Route B is in progress: B1, B2 and B3 are done, so price libraries, customers and quotes can be saved and loaded as JSON. The full path is mapped in [docs/plan-sitio-web.md](docs/plan-sitio-web.md).
- **Next step:** Route B4 — migrate JSON persistence to SQLite. Not started yet.

## Status
- [x] Project setup
- [x] Stage 1: price library
- [x] Stage 2: customer directory
- [x] Stage 3: quote calculator
- [x] Stage 4: quote assembly
- [x] Stage 5: PDF export

## Scope

**Now:** core Python engine — price library, customer directory, quote calculator, quote assembly, customer-facing PDF export, and an end-to-end console demo.

**Not yet:** web interface, HTTP API, database, authentication, or deployment.

This core is designed to be reused later by an API and a web UI.

## How it fits together

1. `price_library.py` — reusable price items.
2. `customers.py` — customer directory.
3. `calculator.py` — quote lines and project total.
4. `quote.py` — internal quote and customer-facing view.
5. `pdf_export.py` — customer-facing PDF.
6. `main.py` — end-to-end demo that uses all of them.
7. `storage.py` — save and load data as JSON files.
8. `quote_storage.py` — save and load quotes as JSON, handling `Decimal` amounts as text.

## Install

```powershell
python -m pip install -r requirements.txt
```

The only external dependency is `fpdf2`, used to generate the PDF.

For development and tests:

```powershell
python -m pip install -r requirements-dev.txt
```

## How to run

```powershell
python main.py
```

This runs the full flow with sample data and writes `output/quote.pdf`.

## How to test

All modules use `pytest`. From the project root:

```powershell
python -m pytest
```

Expected:

```
51 passed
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