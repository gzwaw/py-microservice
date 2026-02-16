from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent

class Settings(BaseSettings):
    # Dane bazy danych
    DATABASE_URL: str = f"sqlite:///{BASE_DIR}/data/sql_app.db"
    
    # Konfiguracja Workera
    WORKER_MAX_THREADS: int = 10
    WORKER_BATCH_SIZE: int = 30
    WORKER_SLEEP_TIME: float = 1.0  # sekundy
    
    # Konfiguracja Cleanera
    CLEAN_OLD_DATA_DAYS: int = 7
    CLEANER_INTERVAL_HOURS: int = 24

    # Pydantic v2: Konfiguracja ładowania z pliku .env
    model_config = SettingsConfigDict(
        env_file=f"{BASE_DIR}/.env",
        env_file_encoding="utf-8",
        extra="ignore" # ignoruj dodatkowe zmienne w .env
    )

# Singleton - tworzymy jedną instancję do użytku w całej aplikacji
settings = Settings()