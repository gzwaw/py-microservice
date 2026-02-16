import uuid
from datetime import datetime, timezone

from app.infrastructure.database import Base, engine, SessionLocal
from app.infrastructure.models.webhook import WebhookORM, WebhookStatusORM
from app.domain.models.webhook import WebhookStatus

def seed_db(count: int = 100):
    # Tworzymy tabele, jeśli jeszcze nie istnieją

    print("Inicjalizacja struktury bazy danych...")

    Base.metadata.create_all(bind=engine)

    seed_status()
    seed_webhooks(count)

    print("Baza danych jest gotowa do pracy.")


def seed_status():
    db = SessionLocal()
    try:
        print("Sprawdzanie statusów w bazie danych...")
        
        # Definiujemy pożądane statusy na podstawie Enuma domeny
        expected_statuses = [
            {"id": WebhookStatus.PENDING.value, "name": "PENDING"},
            {"id": WebhookStatus.PROCESSING.value, "name": "PROCESSING"},
            {"id": WebhookStatus.COMPLETED.value, "name": "COMPLETED"},
            {"id": WebhookStatus.FAILED.value, "name": "FAILED"},
        ]

        for status_data in expected_statuses:
            # Sprawdzamy, czy status o takim ID już istnieje
            exists = (
                db.query(WebhookStatusORM)
                .filter_by(id=status_data["id"])
                .first()
            )
            
            if not exists:
                new_status = WebhookStatusORM(
                    id=status_data["id"], 
                    name=status_data["name"]
                )
                db.add(new_status)
                print(
                    f"Dodano status: {status_data['name']}" 
                    f"(ID: {status_data['id']})"
                )
            else:
                print(f"Status {status_data['name']} już istnieje.")

        db.commit()
        print("Inicjalizacja zakończona pomyślnie.")
        
    except Exception as e:
        db.rollback()
        print(f"Błąd podczas seedowania bazy: {e}")
    finally:
        db.close()


def seed_webhooks(count: int = 100):
    """Generuje testowe webhooki."""
    db = SessionLocal()
    try:        
        pending_status = (
            db.query(WebhookStatusORM)
            .filter_by(name="PENDING")
            .first()
        )
        
        if not pending_status:
            print(
                "Błąd: Nie znaleziono statusu PENDING w bazie. " 
                "Uruchom najpierw seed_status."
            )
            return

        print(f"Generowanie {count} rekordów...")
        
        # Tworzymy listę obiektów w pamięci
        webhooks = []
        for i in range(count):
            webhook = WebhookORM(
                external_id=str(uuid.uuid4()),
                event_type="user.created",
                payload={
                    "user_id": i,
                    "email": f"test_{i}@example.com",
                    "source": "seeder"
                },
                # Przypisujemy cały obiekt relacji - "dobra praktyka" w SQLAlchemy
                status=pending_status,
                created_at=datetime.now(timezone.utc)
            )
            webhooks.append(webhook)
        
        # Dodajemy całą listę na raz (Bulk add)
        db.add_all(webhooks)
        db.commit()
        print(f"Pomyślnie dodano {count} rekordów do bazy!")
        
    except Exception as e:
        db.rollback()
        print(f"Błąd zasilania: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    seed_db(100)