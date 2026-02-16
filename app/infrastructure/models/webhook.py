from datetime import datetime, timezone
from typing import Any, Dict

from sqlalchemy import Column, Integer, String, DateTime, JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database import Base
    
class WebhookStatusORM(Base):
    __tablename__ = "webhook_statuses"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)


class WebhookORM(Base):
    __tablename__ = "webhooks"

    # id = Column(Integer, primary_key = True, index = True)
    id: Mapped[int] = mapped_column(primary_key=True)

    # To jest Twoje ID przychodzące z requesta
    external_id: Mapped[str] = mapped_column(String, unique=True, 
                                             index=True, nullable=False)

    # produkcyjnie event_type byłby pewnie oddzielną tabelą
    event_type: Mapped[str] = mapped_column(String, nullable=False)

    # payload przyjmujemy jako json, bo nie robimy z nim nic w ćwiczeniu
    payload: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    
    retries_count: Mapped[int] = mapped_column(Integer, default=0, 
                                               nullable=False)
    next_attempt_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    # Daty procesowe
    created_at: Mapped[datetime] = mapped_column(
        DateTime, 
        insert_default=lambda: datetime.now(timezone.utc)
    )
    modified_at: Mapped[datetime | None] = mapped_column(
        DateTime, 
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=True
    )
    
    # Relacja do statusów
    status_id: Mapped[int] = mapped_column(ForeignKey("webhook_statuses.id"))

    # "WebhookStatusORM" w cudzysłowie to odroczona referencja 
    # (Forward reference) - pozwala uniknąć zależności cyklicznej
    # Python będzie się spodziewał, że ta klasa będzie dostępna po
    # wczytaniu wszystkich plików
    status: Mapped["WebhookStatusORM"] = relationship("WebhookStatusORM")