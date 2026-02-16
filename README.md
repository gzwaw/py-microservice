## Opis architektury:

Architektura zgodna z zasadami Clean Architecture, z naciskiem na separację odpowiedzialności pomiędzy dedykowane warstwy.
Aplikacja podzielona jest na dwie części: web service, wystawiający API dla użytkownika, pozwalające na przyjęcie i odczytanie webhooków, oraz aplikację CLI, uruchamiającą w tle workery Processor (odpowiedzialny za przetwarzanie webhooków) i Cleaner (kontrolujący czas życia danych).

1. Warstwa API (app/api): oparta na FastAPI, odpowiada za endpointy, podstawową walidację (Pythantic) oraz zawiera mechanizm ograniczający liczbę żądań (rate limiting), wdrożony dla endpointa /webhooks (10 na minutę dla jedengo IP).
2. Warstwa aplikacyjna (app/application): obsługuje procesy biznesowe. W niej zdefiniowany jest serwis obsługujący żądania z API oraz definicje workerów Processor i Cleaner.
3. Warstwa serwisowa (app/core): zawiera definicje procesów obsługujących mechanizmy serwisu, ale niezwiązanych z działaniami biznesowymi - aktualnie wyłącznie klasa Limiter, obsługująca rate limiting w API.
4. Warstwa domenowa (app/domain): zawiera definicje obiektów biznesowych (Webhook, WebhookStatus). To również meijsce, gdzie znajdowałyby się procesy biznesowe.
5. Warstwa infrastruktury (app/infrastructure): zawiera definicje obiektów bazodanowych oraz odpowiada za obsługę danych przy użyciu SqlAlchemy. Przechowuje również plik konfiguracyjny, sterujący logiką aplikacji.

## Cykl życia Webhooka:

1. Przyjęcie żądania przez endpoint /webhook.
2. Weryfikacja unikalności - jeśli webhook o podanym kluczu znajduje się już w bazie, to ta informacja jest zwracana do użytkownika wraz z aktualnym statusem webhooka.
3. Webhook zostaje dodany do bazy danych ze statusem PENDING.
4. Webhook zostaje podjęty przez proces workera.
5. Webhook zostaje przekazany do wątku Processor, który wykonuje operacje biznesowe i stosownie ustawia jego status (PROCESSING - COMPLETED).
6. W przypadku niepowodzenia Processor inkrementuje kolumnę retries_count i oblicza czas następnej próby w kolumnie next_attempt_at. System pozwala na ograniczoną liczbę powtórzeń tego samego webhooka (domyślnie 5), każde z dłuższym czasem oczekiwania. Po osiągnięciu maksymalnej liczby powtórzeń webhook zostaje oznaczony statusem FAILED i nie będzie podejmowany do obsługi.
7. Webhook zostaje usunięty przez proces Cleaner, kiedy jego czas życia (zdefiniowany w konfiguracji) dobiegnie końca. Usuwane są tylko rekordy o statusie COMPLETED oraz FAILED.

## Inicjalizacja:

Projekt jest skonteneryzowany przy użyciu aplikacji Docker. 
Pierwszy serwis w docker-compose uruchamia skrypt debug.py, który tworzy tabele i zasila je testowymi danymi.
Dane przechowywane są w wolumenie ./data, co pozwala na zachowanie bazy SQLite pomiędzy restartami kontenera.

Aby uruchomić projekt należy na poziomie katalogu głównego wywołać polecenie: 
> docker-compose up --build -d

Web API będzie domyślnie dostępne pod adresem 
> http://localhost:8000/docs

## Decyzje projektowe

1. Anemic Entities zamiast Rich Entities - przy niedużej skali projektu rozdzielenie danych od logiki jest czytelniejsze.
2. Direct Dependency - zrezygnowałem z abstrakcyjnych interfejsów, ponieważ przy jednym typie źródła danych (SQLite) byłoby to nadmiarowe. 
3. Uproszczona inicjalizacja - zamiast systemu migracji bazy danych używam prostego skryptu debug.py, który zakłada, że baza danych jest pusta, albo nie istnieje. Takie podejście ułatwia pracę developerską, zapewniając, że po każdej zmianie programista zaczyna ze stałym zestawem danych testowych i statusów.
4. Asynchroniczność oparta na bazie danych - traktuję bazę danych jako kolejkę, aby uniknąć zależności od dodatkowych zewnętrznych narzędzi (Redis, RabbitMQ, etc). Takie podejście pozwala na uproszczenie mechanizmu kolejkowania i zmniejsza ryzyko utraty danych w sytuacji awaryjnej (np zanik zasilania). Kosztem tej decyzji jest mniejsza wydajność - dedykowane systemy kolejkowe potrafią obsługiwać tysiące zadań na sekundę.

## TODO

1. Użycie bazy danych typu Server-side, np Sql Server, Oracle, PostgreSQL. SQLite jest wąskim gardłem tej aplikacji, ze względu na blokowanie całego pliku .db podczas zapisu.
2. Dodanie sortowania, stronnicowania i filtrowania do endpointa zwracającego wszystkie webhooki.
3. Dodanie ręcznego zarządzania webhookami, którym nadano status FAILED, np. w postaci dodatkowego endpointa umożliwiającego ręczną edycję rekordów.
4. Autentykacja i autoryzacja - w serwisie produkcyjnym kluczowe byłoby, aby każdy użytkownik miał dostęp tylko do swoich webhooków.