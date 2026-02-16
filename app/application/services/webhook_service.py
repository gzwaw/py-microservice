from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.domain.models.webhook import Webhook, WebhookStatus
from app.infrastructure.repositories.webhook_repository import WebhookRepository

class WebhookService:
    def __init__(self, db: Session):
        self.repository = WebhookRepository(db)
        self.db = db

    def get_all(self):
        return self.repository.get_all()

    def get_by_key(self, key: str):
        return self.repository.get_by_external_id(key)
    
    def get_by_id(self, id: int):
        return self.repository.get_by_id(id)
    
    def update_webhook_status(self, id: int, status: WebhookStatus):
        return self.repository.update_webhook_status(id, status)

    def create_webhook(self, external_id: str, event_type: str, payload: dict) -> dict:
        existing_webhook = self.repository.get_by_external_id(external_id)
        
        if existing_webhook:
            return {
                "is_duplicate": True,
                "external_id": existing_webhook.external_id,
                "status": existing_webhook.status.name
            }

        # Mapowanie na model domenowy
        new_webhook = Webhook(
            external_id=external_id,
            event_type=event_type,
            payload=payload,
            status=WebhookStatus.PENDING,
            retries_count=0
        )

        # Zapis przez repozytorium
        self.repository.save(new_webhook)
        
        return {
            "is_duplicate": False,
            "external_id": new_webhook.external_id
        }
    

    def mark_as_failed(self, id: int, max_retries: int=5):
        webhook_orm = self.repository.get_by_id(id)
        if not webhook_orm:
            return

        webhook_orm.retries_count += 1
        
        if webhook_orm.retries_count >= max_retries:
            webhook_orm.status_id = WebhookStatus.FAILED  # Ostateczna porażka (DLQ)
        else:
            # dla każdego kolejnego faila zwiększamy czas oczekiwania o ^2
            delay_minutes = webhook_orm.retries_count ** 2
            webhook_orm.next_attempt_at = datetime.utcnow() + timedelta(minutes=delay_minutes)
            webhook_orm.status_id = WebhookStatus.PENDING # Wraca do kolejki

        self.db.commit()