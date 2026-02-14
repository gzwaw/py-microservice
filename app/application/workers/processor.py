import time
from concurrent.futures import ThreadPoolExecutor

import signal
from typing import List, cast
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
        
        # Rejestracja sygnałów (Graceful Shutdown). Pozwala na sterowanie zamknięciem
        # aplikacji cli z jej okna terminala
        # SIGINT - interrupt - CTRL+C w konsoli
        # SIGTERM - terminate - wysyłany przy zamknięciu konsoli, dockera, etc.
        # SIGKILL - wysyłany przez system, natychmiast ubija program, nie można reagować
        signal.signal(signal.SIGINT, self.stop)
        signal.signal(signal.SIGTERM, self.stop) 

    # dodatkowe parametry wymagane przez OS.
    # "_" jest konwencją sygnalizującą, że nie będą używane
    def stop(self, _signum, _frame):
        """Metoda wywoływana przy Ctrl+C lub zamknięciu procesu."""
        print("\nZatrzymywanie processora... Czekam na zakończenie wątków.")
        self.running = False
        # Shutdown(wait=True) sprawi, że program poczeka, aż wątki skończą obecne zadanie
        self.executor.shutdown(wait=True)


    def get_next_batch(self) -> List[int]:
        """
        Pobiera ID rekordów PENDING i rezerwuje je, zmieniając status na PROCESSING.
        """
        db: Session = SessionLocal()
        try:
            # Wyszukuję rekordy oczekujące na przetworzenie
            batch = (
                db.query(WebhookORM)
                .filter(WebhookORM.status == WebhookStatus.PENDING)
                .limit(settings.WORKER_BATCH_SIZE)
                .all()
            )

            if not batch:
                return []

            
            # rzutowanie item.id, bo SqlAlchemy zwraca dane jako obiekty Column
            # cast, bo jesteśmy pewni, że to będzie int
            batch_ids: List[int] = [cast(int, item.id) for item in batch]
            
            # Zmiana statusów w bazie na PROCESSING
            (
                db.query(WebhookORM)
                .filter(WebhookORM.id.in_(batch_ids))
                .update(
                    {"status": WebhookStatus.PROCESSING},                     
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
        """Główna pętla orkiestratora."""
        print(f"Processor uruchomiony (wątki: {settings.WORKER_MAX_THREADS})")
        
        while self.running:
            # Pobierz paczkę zarezerwowanych ID
            ids = self.get_next_batch()

            if not ids:
                time.sleep(settings.WORKER_SLEEP_TIME)
                continue

            # Rozdziel robotę do puli wątków
            for webhook_id in ids:
                self.executor.submit(self._process_single_webhook, webhook_id)



    # przekazuję id webhooka, zamiast całego obiektu, bo obiekt db
    # nie może wędrować pomiędzy wątkami - DetachedInstanceError
    def _process_single_webhook(self, webhook_id: int):
        # Każdy wątek otwiera własne połączenie
        db: Session = SessionLocal()
        try:
            webhook = (
                db.query(WebhookORM)
                  .filter(WebhookORM.id == webhook_id)
                  .first() 
            )

            if not webhook:
                return
            
            try:
                webhook.status = "PROCESSING"
                db.commit()
                
                # zaślepka udająca przetwarzanie webhooka
                time.sleep(5)
                
                webhook.status = "SUCCESS" 
            except Exception:
                webhook.status = "FAILED"
            
            db.commit()

        except Exception as e:
            db.rollback()
            print(f"Błąd krytyczny wątku dla ID {webhook_id}: {e}")
        finally:            
            db.close()