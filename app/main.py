from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.api.routes import router as webhook_router
from app.core.limiter import limiter
from app.infrastructure.database import (
    engine, 
    Base, 
    SessionLocal, 
    seed_statuses
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 1. Tworzenie tabel (jeśli nie istnieją)
    Base.metadata.create_all(bind=engine)
    
    # 2. Inicjalizacja statusów
    db = SessionLocal()
    try:
        seed_statuses(db)
    finally:
        db.close()
        
    yield  # Tutaj startuje aplikacja
    # Tutaj można dodać logikę zamykania (shutdown)

app = FastAPI(title="Webhook System")

# podpięcie rate limiter
app.state.limiter = limiter

# Obsługa błędu "Too Many Requests"
@app.exception_handler(RateLimitExceeded)
async def custom_rate_limit_handler(
    request: Request, 
    exc: RateLimitExceeded
) -> Response:

    """Opakowanie handlera, aby uciszyć błędy typowania."""
    return _rate_limit_exceeded_handler(request, exc)

app.include_router(webhook_router, prefix="/api/v1")

# To polecenie tworzy tabele, jeśli nie istnieją
Base.metadata.create_all(bind=engine)