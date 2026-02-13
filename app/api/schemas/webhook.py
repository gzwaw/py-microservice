from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

class WebhookRequest(BaseModel):
    idempotency_key: str
    event_type: str
    payload: dict[str, Any]

class WebhookResponse(BaseModel):
    # mapuje external_id z bazy na idempotency_key w response
    idempotency_key: str = Field(validation_alias = "external_id")
    event_type: str
    payload: dict[str, Any]
    status: str
    created_at: datetime
    modified_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

    # SQLAlchemy przy joinedload przekazuje do Pydantica cały obiekt statusu. 
    # Ten krótki walidator sprawdza: "Hej, jeśli dostałeś obiekt statusu, 
    #   to weź tylko jego nazwę (np. 'PENDING') i to przekaż dalej jako string".
    @field_validator("status", mode="before")
    @classmethod
    def transform_status(cls, v: Any) -> str:
        # Jeśli v jest obiektem WebhookStatusORM, wyciągnij jego nazwę
        if hasattr(v, "name"):
            return v.name
        return str(v)