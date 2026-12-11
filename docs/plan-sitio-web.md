# Plan — De motor de presupuestos a sitio web completo

Fecha: 2026-12-10  
Proyecto: `trade-quote-backend`

Este documento resume dónde estamos, cómo se ve un sitio web completo para este proyecto y cuál es el camino recomendado para seguir aprendiendo paso a paso. No implementa cambios: sirve como mapa.

## 1. Dónde estamos hoy

### Fase completada: Phase 1 — Core engine

Ya tenemos el núcleo de negocio en Python, construido una función a la vez:

- `price_library.py`: crear ítems de precio, agregarlos a una lista y buscarlos por nombre.
- `customers.py`: crear clientes, agregarlos a una lista y buscarlos por nombre.
- `calculator.py`: calcular una línea de presupuesto y el total, usando `Decimal` y validando valores negativos.
- `quote.py`: armar el presupuesto completo y generar una vista pública segura (`customer_view`).
- `pdf_export.py`: exportar la vista pública a PDF con `fpdf2`.

También existen:

- `README.md` con overview, instalación, ejecución y mapas conceptuales.
- `docs/ROADMAP.md` con el historial y el plan.
- 5 mapas conceptuales SVG en `docs/`.
- `requirements.txt` con `fpdf2==2.9.0`.

### Lo que el proyecto ya puede hacer

Si alguien lo usa desde Python, hoy puede:

1. Definir precios reutilizables.
2. Registrar clientes.
3. Medir cantidades y calcular subtotales/total.
4. Armar un presupuesto interno.
5. Generar una versión pública segura (sin datos internos).
6. Exportar un PDF en `output/`.

### Lo que todavía no es

- No es un sitio web (no hay páginas, formularios ni botones).
- No hay API HTTP (otro sistema no puede pedir acciones por URL).
- No hay base de datos (los datos no se guardan al cerrar el programa).
- No hay login/usuarios.
- No hay deploy/publicación en internet.
- Los tests son `assert` inline; todavía no hay suite `pytest`.

## 2. Cómo se ve un sitio web completo

```text
[ Navegador del usuario ]
        |
        v
[ Frontend / Pantallas ]  (formularios, tablas, botones)
        |  HTTP (request/response)
        v
[ Backend / API ]         (rutas, reglas, validación)
        |
        +--> [ Motor de negocio ]  <- YA EXISTE
        |
        +--> [ Base de datos ]     (precios, clientes, presupuestos)
        |
        +--> [ Archivos / PDF ]
```

Piezas transversales (atraviesan todo):

- Validación y errores claros.
- Autenticación/usuarios.
- Tests automáticos.
- Deploy.
- Logs/monitoreo.

### Pantallas típicas

- Inicio / resumen.
- Precios: listar, crear, buscar, editar.
- Clientes: listar, crear, buscar, editar.
- Nuevo presupuesto: elegir cliente, agregar líneas, ver total.
- Detalle de presupuesto: ver datos y descargar PDF.
- Historial de presupuestos.
- Login (más adelante).

## 3. Dónde estamos parados en ese mapa

- [x] Motor de negocio
- [x] Generación PDF local
- [~] Validación (parcial)
- [~] Tests automatizados (inline asserts, no pytest)
- [ ] Persistencia / base de datos
- [ ] API HTTP
- [ ] Frontend / Web UI
- [ ] Autenticación / usuarios
- [ ] Deploy

Conclusión: ya tenemos la base más importante (la lógica). Falta envolver ese motor para que una persona lo use desde un navegador.

## 4. Caminos señalizados

La metodología se mantiene en cualquier ruta: una pieza chica -> explicar -> probar -> commit -> parar.

### Ruta A — Consolidar el motor (recomendada para empezar)

Para qué: crear una red de seguridad antes de agregar capas.

- [ ] A1. Configurar `pytest` y mover checks de `price_library` a `tests/`
- [ ] A2. Mover checks de `customers` a tests
- [ ] A3. Mover checks de `calculator` a tests (incluye `ValueError` y `Decimal`)
- [ ] A4. Mover checks de `quote` a tests
- [ ] A5. Agregar test de `pdf_export` (archivo temporal)
- [ ] A6. Agregar demo end-to-end por consola (`main.py`)

Ganás: confianza y menos riesgo de romper lo que ya funciona.

### Ruta B — Persistencia

Para qué: que los datos no se pierdan.

- [ ] B1. Guardar/cargar price library en JSON
- [ ] B2. Guardar/cargar customers en JSON
- [ ] B3. Guardar/cargar quotes en JSON
- [ ] B4. Migrar a SQLite

### Ruta C — API (HTTP)

Para qué: que la web pueda usar el motor.

- [ ] C1. Elegir framework (FastAPI/Flask) + `GET /health`
- [ ] C2. Endpoints de precios
- [ ] C3. Endpoints de clientes
- [ ] C4. Endpoint para calcular/crear presupuesto
- [ ] C5. Endpoint para descargar PDF
- [ ] C6. Validación y errores claros

### Ruta D — Web UI

Para qué: interfaz visible en el navegador.

- [ ] D1. Pantalla mínima conectada al motor
- [ ] D2. Pantalla de precios
- [ ] D3. Pantalla de clientes
- [ ] D4. Pantalla de nuevo presupuesto
- [ ] D5. Detalle de presupuesto + descarga PDF

### Ruta E — Producto completo

Para qué: acercarlo a un sitio real.

- [ ] E1. Base de datos real
- [ ] E2. Autenticación/usuarios
- [ ] E3. Historial de presupuestos
- [ ] E4. Deploy

## 5. Orden recomendado

Orden sugerido (aprendizaje sólido, sin saltos):

1. A1-A6: consolidar motor y tests
2. B1-B2: persistencia simple en JSON
3. C1-C6: API HTTP
4. D1-D5: interfaz web
5. B4/E1: base de datos real
6. E2-E4: auth + deploy

Atajo válido: hacer una pantalla mínima (D1) después de A1 para motivación visual, pero sin meter lógica de negocio en la pantalla.

## 6. Decisión actual

- Se agregará al README: link al roadmap, sección de alcance (Scope) y nota de reutilización futura por API/UI.
- Se actualizó `docs/ROADMAP.md` con Phase 1 (completada) y Phase 2 (planificada), manteniendo la constancia del trabajo hecho.
- Se crea este informe en Markdown y PDF.
- La Ruta A1 (`pytest`) NO se implementa ahora. Se arranca mañana por la mañana, cuando se decida.

## 7. Nota sobre pytest (próximo paso, cuando toque A1)

`pytest` es una herramienta que ejecuta pruebas automáticamente. Permite mover los `assert` actuales a archivos `tests/test_*.py`, correr toda la suite con un solo comando (`python -m pytest`) y obtener reportes claros cuando algo falla. Se usará como red de seguridad antes de agregar persistencia, API y web UI.
