FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Kopiujemy pliki konfiguracyjne projektu
COPY pyproject.toml .
# Jeśli masz plik README.md (wymagany w Twoim pyproject.toml), musisz go skopiować
COPY README.md . 

# Instalujemy projekt i zależności (pip sam ogarnie pyproject.toml)
RUN pip install --no-cache-dir .

COPY . .

ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]