from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import IntEnum
from typing import Any, Optional


class WebhookStatus(IntEnum):
    """Definiuje dozwolone stany procesowania webhooka."""
    PENDING = 1
    PROCESSING = 2
    COMPLETED = 3
    FAILED = 4


@dataclass
class Webhook:
    # external_id zamiast idempotency_key, żeby nie być zależnym od dostawcy webhooków
    external_id: str
    event_type: str
    payload: dict[str, Any]
    # field() - pozwala na przypisywanie indywidualnych wartości polom w różnych instancjach klasy
    # default_factory - aby funkcja wywołała się przy każdym nowym obiekcie
    # samo created_at: datetime = datetime.now(timezone.utc) przypisałoby każdej instancji czas z 
    #   momentu importu modułu (uruchomienia aplikacji)
    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    modified_at: Optional[datetime] = None
    status: WebhookStatus = WebhookStatus.PENDING
    retries_count: int = 0
    next_attempt_at: Optional[datetime] = None