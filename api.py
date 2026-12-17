from fastapi import FastAPI

app = FastAPI()


@app.get("/health")
def health() -> dict[str, str]:
    """Verifica que el servicio de la API esté activo y respondiendo."""
    return {"status": "ok"}
