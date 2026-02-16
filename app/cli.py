import threading
import time
import typer
from typing import Optional, List
from enum import IntEnum

from app.application.workers.processor import WebhookProcessor
from app.application.workers.cleaner import WebhookCleaner
from app.infrastructure.database import SessionLocal
from app.infrastructure.models.webhook import WebhookORM

app = typer.Typer(
    help = "CLI do zarządzania workerami mikroserwisu Webhooków."
)


class MenuOption(IntEnum):
    PROCESSOR = 1
    CLEANER = 2
    BOTH = 3


def start_processor() -> threading.Thread:
    """Tworzy i uruchamia wątek procesora."""
    processor = WebhookProcessor()
    # daemon=True pozwala na ubicie wątku przez system, 
    # gdy główny CLI zakończy pracę
    thread = threading.Thread(
        target=processor.run, 
        name="ProcessorThread", 
        daemon=True
    )
    thread.start()
    return thread


def start_cleaner() -> threading.Thread:
    """Tworzy i uruchamia wątek cleanera."""
    cleaner = WebhookCleaner()
    thread = threading.Thread(
        target=cleaner.run, 
        name="CleanerThread", 
        daemon=True
    )
    thread.start()
    return thread


@app.command(name="run-processor")
def run_processor_cmd():
    """Uruchamia procesor w trybie ciągłym dla Dockera."""
    typer.echo("Uruchamiam processor w trybie kontenerowym...")
    thread = start_processor()
    try:
        while thread.is_alive():
            time.sleep(1)
    except KeyboardInterrupt:
        typer.echo("Zamykanie procesora...")


@app.command()
def menu(option: Optional[int] = None):

    if not option:
        typer.echo("Aby uruchomić processor wciśnij 1.")
        typer.echo("Aby uruchomić cleaner wciśnij 2.")
        typer.echo("Aby uruchomić oba wciśnij 3.")
        choice = typer.prompt("> ", type=int)
        option = MenuOption(choice)

    active_threads: List[threading.Thread] = []

    if option in (MenuOption.PROCESSOR, MenuOption.BOTH):
        typer.echo("Uruchamiam processor.")
        #uruchom processor
        active_threads.append(start_processor())
    
    if option in (MenuOption.CLEANER, MenuOption.BOTH):
        typer.echo("Uruchamiam cleaner.")
        #uruchom cleaner
        active_threads.append(start_cleaner())

    if active_threads:
        typer.echo("System działa. Naciśnij Ctrl+C, aby zakończyć.")
        try:
            while any(t.is_alive() for t in active_threads):
                time.sleep(0.5) # Program co pół sekundy sprawdza, czy żyje
        except KeyboardInterrupt:
            typer.echo("\nOtrzymano sygnał przerwania. Zamykanie...")


@app.command()
def reset(
    force: bool = typer.Option(
        False, 
        "--force", 
        "-f", 
        help="Usuwa dane bez pytania o potwierdzenie"
    )
):
    """Usuwa wszystkie przetworzone i oczekujące webhooki z bazy danych."""
    if not force:
        confirm = typer.confirm(
            "Czy na pewno chcesz usunąć WSZYSTKIE webhooki z bazy?"
        )
        if not confirm:
            typer.echo("Anulowano.")
            raise typer.Abort()

    db = SessionLocal()
    try:
        # Usuwamy rekordy z tabeli webhooks
        # Używamy delete(), co jest szybsze niż pobieranie 
        # i usuwanie każdego z osobna
        count = db.query(WebhookORM).delete()
        db.commit()
        typer.echo(f"Pomyślnie usunięto {count} rekordów.")
    except Exception as e:
        db.rollback()
        typer.echo(f"Błąd podczas czyszczenia bazy: {e}")
    finally:
        db.close()



if __name__ == "__main__":
    app()