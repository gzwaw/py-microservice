from datetime import datetime
from typing import List, Optional

from sqlalchemy.orm import Session, joinedload
from app.domain.models.webhook import Webhook, WebhookStatus
from app.infrastructure.models.webhook import WebhookORM, WebhookStatusORM


class WebhookRepository:
    def __init__(self, session: Session):
        self.session = session


    def get_all(self) -> List[WebhookORM]:        
        # w środowisku produkcyjnym, przy wysokim obciążeniu, należałoby 
        # tu dodać stronnicowanie, ale do testowania wystarczy
        # joinedload - "eager loading" - ładuje z danymi z tabel joinowanych
        return (
            self.session.query(WebhookORM)
            .options(joinedload(WebhookORM.status))
            .all()
        )


    def get_retryable_webhooks(self, limit: int = 10):
        return (self.session.query(WebhookORM)
            .filter(
                WebhookORM.status == WebhookStatus.PENDING,
                WebhookORM.retries_count > 0,
                WebhookORM.next_attempt_at <= datetime.utcnow()
            )
            .limit(limit)
            .all())
    

    # joinedload - "eager loading" - ładuje z danymi z tabel joinowanych
    def get_by_external_id(self, external_id: str) -> Optional[WebhookORM]:
        return (
            self.session.query(WebhookORM)
            .options(joinedload(WebhookORM.status))
            .filter(WebhookORM.external_id == external_id)
            .first()
        )


    def get_by_id(self, id: int) -> Optional[WebhookORM]:
        return (
            self.session.query(WebhookORM)
                .options(joinedload(WebhookORM.status))
                .filter(WebhookORM.id == id)
                .first() 
        )
    

    def update_webhook_status(self, id: int, status: WebhookStatus):
        webhook = self.get_by_id(id)

        if not webhook:
            raise RuntimeError(
                f"Nie można zaktualizować statusu webhooka o id {id} "
                "- webhook nie istnieje")

        webhook.status_id = status.value
        self.session.commit()
        

    def save(self, webhook: Webhook) -> Webhook:
        # Pobieramy ID statusu z tabeli słownikowej
        status_record = self.session.query(WebhookStatusORM).filter_by(
            id = webhook.status.value
        ).first()

        if not status_record:
            # Rzucamy błąd infrastrukturalny - system nie jest zainicjalizowany
            raise RuntimeError(
                f"Status '{webhook.status.value}' not found in database. "
                "Ensure seed_statuses was executed."
            )

        # Tworzymy rekord bazy danych (ORM)
        db_webhook = WebhookORM(
            external_id = webhook.external_id,  # Twoje ID z requesta
            event_type = webhook.event_type,
            payload = webhook.payload,
            status_id = status_record.id
        )

        self.session.add(db_webhook)
        self.session.commit()
        self.session.refresh(db_webhook)
        
        return webhook