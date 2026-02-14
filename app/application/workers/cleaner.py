import time
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.domain.models.webhook import WebhookStatus
from app.infrastructure.database import SessionLocal
from app.infrastructure.models.webhook import WebhookORM
from app.infrastructure.config import settings

class WebhookCleaner:
    def __init__(self):
        self.running: bool = True
        # Pobieramy interwał i retencję z settings (np. 24h i 7 dni)
        self.interval_seconds = settings.CLEANER_INTERVAL_HOURS * 3600
        self.retention_days = settings.CLEAN_OLD_DATA_DAYS

    # dodatkowe parametry wymagane przez OS.
    # "_" jest konwencją sygnalizującą, że nie będą używane
    def stop(self, _signum, _frame):
        """Zatrzymuje pętlę cleanera."""
        self.running = False

    def _get_threshold_date(self) -> datetime:
        """Oblicza datę, powyżej której usuwamy rekordy."""
        return datetime.now() - timedelta(days=self.retention_days)

    def cleanup(self):
        """Wykonuje pojedynczą operację czyszczenia."""
        db: Session = SessionLocal()
        threshold = self._get_threshold_date()
        
        try:
            # Usuwamy stare rekordy (zarówno SUCCESS jak i FAILED)
            deleted_count = (
                db.query(WebhookORM)
                .filter(WebhookORM.created_at < threshold,
                        WebhookORM.status.in_([WebhookStatus.COMPLETED, WebhookStatus.FAILED]))
                .delete(synchronize_session=False)
            )
            db.commit()
            
            if deleted_count > 0:
                print(f"[Cleaner] Usunięto {deleted_count} starych rekordów.")
        except Exception as e:
            db.rollback()
            print(f"[Cleaner] Błąd podczas sprzątania: {e}")
        finally:
            db.close()

    def run(self):
        """Główna pętla cleanera."""
        print(f"[Cleaner] Uruchomiony. Retencja: {self.retention_days} dni.")
        
        while self.running:
            self.cleanup()
            
            # Czekamy na kolejny cykl (np. 24h), 
            # ale sprawdzamy flagę self.running co sekundę, 
            # aby Cleaner mógł się szybko wyłączyć przy zamknięciu aplikacji.
            for _ in range(int(self.interval_seconds)):
                if not self.running:
                    return
                time.sleep(1)