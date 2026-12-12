# Trade Quote Backend

Small, clean Python functions for a quoting tool used by carpenters,
electricians, plumbers and tilers.

Built one function at a time as a learning portfolio project.

See [docs/ROADMAP.md](docs/ROADMAP.md) for the full learning history and next steps.

## Where we are

- **Phase 1 — Core engine: done.** Stages 1-5 built the working business logic: price items, customers, line and total calculation, quote assembly, customer view and PDF export.
- **Phase 2 — From core to web: in progress.** Route A1 is done: `pytest` is set up and `price_library` checks live in `tests/`. The full path is mapped in [docs/plan-sitio-web.md](docs/plan-sitio-web.md).
- **Next step:** Route A2 — move the `customers` checks into `tests/`. Not started yet.

## Status
- [x] Project setup
- [x] Stage 1: price library
- [x] Stage 2: customer directory
- [x] Stage 3: quote calculator
- [x] Stage 4: quote assembly
- [x] Stage 5: PDF export

## Scope

**Now:** core Python engine — price library, customer directory, quote calculator, quote assembly, and customer-facing PDF export.

**Not yet:** web interface, HTTP API, database, authentication, or deployment.

This core is designed to be reused later by an API and a web UI.

## How it fits together

1. `price_library.py` — reusable price items.
2. `customers.py` — customer directory.
3. `calculator.py` — quote lines and project total.
4. `quote.py` — internal quote and customer-facing view.
5. `pdf_export.py` — customer-facing PDF.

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
python customers.py
python calculator.py
python quote.py
python pdf_export.py
```

## How to test

`price_library.py` uses `pytest`. From the project root:

```powershell
python -m pytest
```

Expected:

```
5 passed
```

The other modules still use inline `assert` checks that run with their own commands. Look for:

`customers.py`:

```
Customer checks passed
Add customer checks passed
Find customer checks passed
```

`calculator.py`:

```
Calculate line checks passed
Calculate total checks passed
```

`quote.py`:

```
Build quote checks passed
Customer view checks passed
```

`pdf_export.py`:

```
Export PDF checks passed
```

Generated PDFs go to `output/`, which Git ignores.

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