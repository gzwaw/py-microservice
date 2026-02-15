import time
from concurrent.futures import ThreadPoolExecutor

from typing import Any, List, cast
from sqlalchemy.orm import Session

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
        """
        Pobiera ID rekordów PENDING i rezerwuje je, zmieniając status na PROCESSING.
        """
        db: Session = SessionLocal()
        try:
            # Wyszukuję rekordy oczekujące na przetworzenie
            batch = (
                db.query(WebhookORM)
                .filter(WebhookORM.status_id == WebhookStatus.PENDING.value)
                .limit(settings.WORKER_BATCH_SIZE)
                .all()
            )

            if not batch:
                return []
            
            batch_ids = [item.id for item in batch]
            
            # Zmiana statusów w bazie na PROCESSING
            (
                db.query(WebhookORM)
                .filter(WebhookORM.id.in_(batch_ids))
                .update(
                    {"status_id": WebhookStatus.PROCESSING.value},
                    synchronize_session=False # nie aktualizuj obiektów w pamięci
                )
            )
            
            db.commit()
            return batch_ids

        except Exception as e:
            db.rollback()
            print(f"Błąd podczas pobierania paczki: {e}")
            return []
        finally:
            db.close()


    def run(self):
        """Główna pętla Procesora."""
        print(f"Processor uruchomiony (wątki: {settings.WORKER_MAX_THREADS})")
        
        while self.running:
            # Pobierz paczkę zarezerwowanych ID
            ids = self.get_next_batch()

            print(f"pobrano {len(ids)} rekordów")

            if not ids:
                time.sleep(settings.WORKER_SLEEP_TIME)
                continue

            # Rozdziel robotę do puli wątków
            for webhook_id in ids:
                self.executor.submit(self._process_single_webhook, webhook_id)



    # przekazuję id webhooka, zamiast całego obiektu, bo obiekt db
    # nie może wędrować pomiędzy wątkami - DetachedInstanceError
    def _process_single_webhook(self, webhook_id: int):
        
        start_msg = f"Rozpoczynam procesowanie webhooka {webhook_id}..."
        status_text = "??"

        # Każdy wątek otwiera własne połączenie
        db: Session = SessionLocal()
        try:
            webhook = (
                db.query(WebhookORM)
                  .filter(WebhookORM.id == webhook_id)
                  .first() 
            )

            if not webhook:
                status_text = "NOT WEBHOOK"
                return
            
            try:
                webhook.status_id = WebhookStatus.PROCESSING.value
                db.commit()
                
                # zaślepka udająca przetwarzanie webhooka
                time.sleep(5)
                status_text = "OK"
                webhook.status_id = WebhookStatus.COMPLETED.value
                
            except Exception:
                webhook.status_id = WebhookStatus.FAILED.value
                status_text = "EXCEPTION"

            db.commit()

        except Exception as e:
            db.rollback()
            status_text = "DB_FAIL"
            print(f"Błąd krytyczny wątku dla ID {webhook_id}: {e}")
        finally:
            db.close()
            print(f"{start_msg} {status_text}")