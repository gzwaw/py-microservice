from typing import List, Optional

from sqlalchemy.orm import Session
from app.domain.models.webhook import Webhook
from app.infrastructure.models.webhook import WebhookORM, WebhookStatusORM


class WebhookRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_all(self) -> List[WebhookORM]:
        # joinedload wymusza pobranie statusu w jednym zapytaniu (Eager Loading)
        # w środowisku produkcyjnym, przy wysokim obciążeniu, należałoby tu dodać
        # stronnicowanie, ale do testowania wystarczy
        return self.session.query(WebhookORM).all()

    def get_by_key(self, key: str) -> Optional[WebhookORM]:
        return self.session.query(WebhookORM).filter_by(external_id = key).first()

    def save(self, webhook: Webhook) -> Webhook:
        # Pobieramy ID statusu z tabeli słownikowej
        status_record = self.session.query(WebhookStatusORM).filter_by(
            name = webhook.status.value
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