from fastapi import FastAPI, Response, status

from app import db

app = FastAPI(title="Credit API", version="0.1.0")


@app.get("/health", tags=["service"])
def health() -> dict[str, str]:
    """Liveness: процесс жив."""
    return {"status": "ok"}


@app.get("/health/ready", tags=["service"])
def ready(response: Response) -> dict[str, str]:
    """Readiness: есть соединение с БД."""
    if not db.ping():
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "unavailable", "db": "down"}
    return {"status": "ok", "db": "up"}
