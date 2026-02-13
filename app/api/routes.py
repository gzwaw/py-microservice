from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.schemas.webhook import WebhookRequest, WebhookResponse
from app.infrastructure.database import get_db
from app.infrastructure.repositories.webhook_repository import WebhookRepository
from app.infrastructure.models.webhook import WebhookORM
from app.domain.models.webhook import Webhook


router = APIRouter()


@router.get("/text")
def get_text():
    return [{"Lorem ipsum dolor sit"}]


@router.get("/", response_model=List[WebhookResponse])
async def get_all_webhooks(db: Session = Depends(get_db)):
    """Pobiera listę wszystkich otrzymanych webhooków."""
    repo = WebhookRepository(db)
    webhooks = repo.get_all()
    
    # Mapowanie z ORM na Response DTO dzieje się automatycznie dzięki response_model
    return webhooks


@router.get("/{key}", response_model=WebhookResponse)
async def get_webhook_by_key(key: str, db: Session = Depends(get_db)):
    """Pobiera konkretny webhook na podstawie idempotency_key."""
    repo = WebhookRepository(db)
    webhook = repo.get_by_key(key)
    
    if not webhook:
        raise HTTPException(status_code=404, detail = "Webhook not found")
        
    return webhook


@router.post("/webhook", status_code = 202)
async def create_webhook(
    request: WebhookRequest, 
    db: Session = Depends(get_db)
):
    repository = WebhookRepository(db)
    
    # Sprawdzenie idempotentności (Wymóg 2)
    # Zanim cokolwiek zrobimy, sprawdzamy czy to ID już u nas było
    exists = db.query(WebhookORM).filter_by(external_id = request.idempotency_key).first()
    
    if exists:
        # Zwracamy 200 OK zamiast błędu, bo klient ponowił znane nam już żądanie
        return {"message": "Webhook already received", "id": exists.external_id}

    # Mapowanie Request -> Domain (na razie uproszczone wewnątrz endpointa)    
    new_webhook = Webhook(
        external_id = request.idempotency_key,
        event_type = request.event_type,
        payload = request.payload
    )

    # Zapis do bazy
    repository.save(new_webhook)
    
    return {"status": "Accepted", "id": new_webhook.external_id}