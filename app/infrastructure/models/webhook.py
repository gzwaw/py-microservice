from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, DateTime, JSON, ForeignKey
from sqlalchemy.orm import relationship

from app.infrastructure.database import Base
    
class WebhookStatusORM(Base):
    """Tabela słownikowa statusów (Lookup Table)."""
    __tablename__ = "webhook_statuses"

    id = Column(Integer, primary_key = True, index = True)
    name = Column(String, unique = True, nullable = False)


class WebhookORM(Base):
    """
    Główna tabela webhooków.
    Zastosowano unikalny indeks na external_id dla zapewnienia idempotentności.
    """
    __tablename__ = "webhooks"

    id = Column(Integer, primary_key = True, index = True)
    # To jest Twoje ID przychodzące z requesta
    external_id = Column(String, unique = True, index = True, nullable = False)
    event_type = Column(String, nullable = False)
    payload = Column(JSON, nullable = False)
    
    # Daty procesowe
    created_at = Column(
        DateTime, 
        default = lambda: datetime.now(timezone.utc)
    )
    modified_at = Column(
        DateTime, 
        onupdate = lambda: datetime.now(timezone.utc)
    )
    
    # Relacja do statusów
    status_id = Column(Integer, ForeignKey("webhook_statuses.id"))
    status = relationship("WebhookStatusORM")