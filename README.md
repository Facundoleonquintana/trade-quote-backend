# Trade Quote Backend

Small, clean Python functions for a quoting tool used by carpenters,
electricians, plumbers and tilers.

Built one function at a time as a learning portfolio project.

See [docs/ROADMAP.md](docs/ROADMAP.md) for the full learning history and next steps.

## Where we are

- **Phase 1 — Core engine: done.** Stages 1-5 built the working business logic: price items, customers, line and total calculation, quote assembly, customer view and PDF export.
- **Phase 2 — From core to web: planned, not started.** The path to an API and a web UI is mapped in [docs/plan-sitio-web.md](docs/plan-sitio-web.md).
- **Next step:** Route A1 — set up `pytest` and move the `price_library` checks into `tests/`. This has not started yet.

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

## How to run

```powershell
python price_library.py
python customers.py
python calculator.py
python quote.py
python pdf_export.py
```

## How to test

The `assert` checks run automatically with the same commands. Look for:

`price_library.py`:

```
All checks passed
Stage 1 checks passed
Calculator checks passed
Find checks passed
```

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