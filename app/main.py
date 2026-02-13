from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import routes
from app.infrastructure.database import engine, Base, SessionLocal, seed_statuses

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

app = FastAPI(lifespan = lifespan)

app.include_router(routes.router, prefix="/api/v1")

# To polecenie tworzy tabele, jeśli nie istnieją
Base.metadata.create_all(bind=engine)