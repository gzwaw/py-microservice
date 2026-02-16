from datetime import datetime, timezone
import time
from concurrent.futures import ThreadPoolExecutor

from typing import Any, List, cast
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.application.services.webhook_service import WebhookService
from app.domain.models.webhook import WebhookStatus
from app.infrastructure.config import settings
from app.infrastructure.database import SessionLocal
from app.infrastructure.models.webhook import WebhookORM


class WebhookProcessor:
    def __init__(self):
        # Flaga sterująca
        self.running = True
        
        # Pula wątków ograniczona przez settings z .env
        self.executor = ThreadPoolExecutor(max_workers=settings.WORKER_MAX_THREADS)
        

    def stop(self, _signum, _frame):
        """Metoda wywoływana przy Ctrl+C lub zamknięciu procesu."""
        print("\nZatrzymywanie processora... Czekam na zakończenie wątków.")
        self.running = False
        # każemy wszystkim wątkom się zakończyć
        self.executor.shutdown(wait=False, cancel_futures=True)


    def get_next_batch(self) -> List[int]:
        """Pobiera rekordy i rezerwuje ich status."""
        with SessionLocal() as db:
            try:
                now = datetime.now(timezone.utc)
                
                batch = (
                    db.query(WebhookORM)
                    .filter(
                        WebhookORM.status_id == WebhookStatus.PENDING.value,
                        # or_ - mechanizm z SqlAlchemy, bo napisanie tu cond1 | cond2 powoduje
                        # że Ruff i Pylance biją się o składnię
                        or_(
                            WebhookORM.next_attempt_at.is_(None),
                            WebhookORM.next_attempt_at <= now
                        )
                    )
                    .limit(settings.WORKER_BATCH_SIZE)
                    .with_for_update()  # Blokada rekordów, by inne procesy ich nie ruszyły
                    .all()
                )

                if not batch:
                    return []

                ids = [w.id for w in batch]

                # AKTUALIZACJA statusu
                for webhook in batch:
                    webhook.status_id = WebhookStatus.PROCESSING.value
                
                db.commit()
                
                return ids
                
            except Exception as e:
                db.rollback()
                print(f"Błąd podczas rezerwacji paczki: {e}")
                return []
            

    def run(self):
        """Główna pętla Procesora."""
        print(f"Processor uruchomiony (wątki: {settings.WORKER_MAX_THREADS})")        
        
        while self.running:
            # Pobieramy ID, otwierając na chwilę sesję wewnątrz tej metody
            ids = self.get_next_batch()

            print(f"Pobrano {len(ids)} rekordów")

            if not ids:
                time.sleep(settings.WORKER_SLEEP_TIME)
                continue

            for webhook_id in ids:
                self.executor.submit(self._process_single_webhook, webhook_id)



    # przekazuję id webhooka, zamiast całego obiektu, bo obiekt db
    # nie może wędrować pomiędzy wątkami - DetachedInstanceError
    def _process_single_webhook(self, webhook_id: int):
        
        start_msg = f"Rozpoczynam procesowanie webhooka {webhook_id}"
        webhook_key = "??"
        status_text = "??"

        with SessionLocal() as db:
            service = WebhookService(db)
            
            try:
                webhook = service.get_by_id(webhook_id)

                if not webhook:
                    status_text = "NOT WEBHOOK"
                    return
                
                webhook_key = webhook.external_id

                try:
                    service.update_webhook_status(webhook_id, WebhookStatus.PROCESSING)
                    
                    # zaślepka udająca przetwarzanie webhooka
                    time.sleep(5)
                    status_text = "OK"

                    service.update_webhook_status(webhook_id, WebhookStatus.COMPLETED)
                    
                except Exception:
                    service.mark_as_failed(webhook_id)
                    status_text = "EXCEPTION"

                db.commit()

            except Exception as e:
                db.rollback()
                status_text = "DB_FAIL"
                print(f"Błąd krytyczny wątku dla ID {webhook_id}: {e}")
            finally:
                db.close()
                print(f"{start_msg}... key: {webhook_key}... {status_text}")