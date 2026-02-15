import uuid
from datetime import datetime, timezone

from app.infrastructure.database import SessionLocal
from app.infrastructure.models.webhook import WebhookORM, WebhookStatusORM

def seed_database(count: int = 100):
    """Generuje testowe webhooki zgodnie z Twoim modelem WebhookORM."""
    db = SessionLocal()
    try:        
        pending_status = db.query(WebhookStatusORM).filter_by(name="PENDING").first()
        
        if not pending_status:
            print("Brak pending status")
            return

        print(f"Generowanie {count} rekordów do tabeli 'webhooks'...")
        
        for i in range(count):
            webhook = WebhookORM(
                external_id=str(uuid.uuid4()),  # Unikalny indeks
                event_type="user.created",
                payload={
                    "user_id": i,
                    "email": f"test_{i}@example.com",
                    "source": "seeder"
                },
                status_id=pending_status.id,  
                created_at=datetime.now(timezone.utc)
            )
            db.add(webhook)
        
        db.commit()
        print("Baza zasilona pomyślnie!")
        
    except Exception as e:
        db.rollback()
        print(f"Błąd zasilania: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    seed_database(100)