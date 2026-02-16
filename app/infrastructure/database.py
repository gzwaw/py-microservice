import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

SQLALCHEMY_DATABASE_URL = os.getenv(
    "DATABASE_URL", 
    "sqlite:////app/data/webhooks.db"
)

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# To jest fundament, który importują modele
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def seed_statuses(db):
    from app.infrastructure.models.webhook import WebhookStatusORM
    from app.domain.models.webhook import WebhookStatus
    
    for status_enum in WebhookStatus:
        exists = (
            db.query(WebhookStatusORM)
            .filter_by(name=status_enum.value)
            .first())
        if not exists:
            db.add(WebhookStatusORM(name=status_enum.value))
    db.commit()