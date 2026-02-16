from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.api.schemas.webhook import WebhookRequest, WebhookResponse
from app.application.services.webhook_service import WebhookService
from app.infrastructure.database import get_db
from app.core.limiter import limiter


router = APIRouter()


@router.get("/ping", status_code=200)
def get_text():
    return [{"ok"}]


@router.get("/", response_model=List[WebhookResponse])
async def get_all_webhooks(db: Session=Depends(get_db)):
    service = WebhookService(db)
    return service.get_all()
    

@router.get("/{key}", response_model=WebhookResponse)
async def get_webhook_by_key(key: str, db: Session=Depends(get_db)):
    service = WebhookService(db)
    webhook = service.get_by_key(key)
    
    if not webhook:
        raise HTTPException(status_code=404, detail="Webhook not found")
        
    return webhook


@router.post("/webhook", status_code = 202)
@limiter.limit("10/minute") # max 10 requestów na minutę z jednego IP
async def create_webhook(
    request: Request, #wymagany przez slowapi limiter
    webhook_request: WebhookRequest, 
    db: Session = Depends(get_db)
):    
    service = WebhookService(db)
    
    result = service.create_webhook(
        external_id=webhook_request.idempotency_key,
        event_type=webhook_request.event_type,
        payload=webhook_request.payload
    )
    
    if result["is_duplicate"]:
        return {
            "message": "Webhook already received", 
            "id": result["external_id"], 
            "status": result["status"]
        }

    return {"status": "Accepted", "id": result["external_id"]}