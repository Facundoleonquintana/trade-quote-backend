# Trade Quote Backend

Small, clean Python functions for a quoting tool used by carpenters,
electricians, plumbers and tilers.

Built one function at a time as a learning portfolio project.

## Status
- [x] Project setup
- [x] Stage 1: price library
- [x] Stage 2: customer directory
- [x] Stage 3: quote calculator
- [x] Stage 4: quote assembly
- [ ] Stage 5: PDF export

## How to run

```powershell
python price_library.py
python customers.py
python calculator.py
python quote.py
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