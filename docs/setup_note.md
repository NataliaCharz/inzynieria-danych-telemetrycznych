# Instrukcja setupu i obsługi projektu

Krótki przewodnik konfiguracji środowiska, codziennej pracy oraz automatycznych sprawdzeń dla kodu w katalogu `analiza/`.

---

## 1. Wymagania wstępne

- **Git**
- **uv** (zarządzanie Pythonem 3.12/3.13 i zależnościami)
- *(Opcjonalnie)* **make** (na Windows można używać bezpośrednio komend `uv run ...` zamiast `make`)

---

## 2. Pierwszy setup

W katalogu głównym projektu uruchom:

```bash
make setup
```

Lub bez `make` (np. na Windows):

```bash
uv sync --group dev
uv run pre-commit install --install-hooks
```

To polecenie:

1. Tworzy `.venv` i instaluje zależności z `pyproject.toml` / `uv.lock`.
2. Instaluje lokalne hooki Git: `pre-commit`, `pre-push` oraz `commit-msg`.

---

## 3. Przygotowanie danych (jednorazowo)

1. Wygeneruj lub umieść plik `LogGenerator_PG/logs.csv`.
2. Przekonwertuj dane do formatu Parquet (tworzy `analiza/dane/logs.parquet` oraz `analiza/dane/logs_sample.parquet`):

```bash
uv run python analiza/00_przygotowanie_danych.py
```

Więcej informacji o strukturze zadań i wczytywaniu danych znajdziesz w `analiza/README.md`.

---

## 4. Codzienna praca i sprawdzanie kodu

Wszystkie kontrole obejmują katalog `analiza/`.

| Zadanie | Z `make` | Bez `make` (`uv`) |
| --- | --- | --- |
| Pełne sprawdzenie (format, lint, typy, testy) | `make checks` | `uv run ruff format --check analiza && uv run ruff check analiza && uv run pyright analiza && uv run pytest analiza` |
| Automatyczne formatowanie | `make format` | `uv run ruff format analiza` |
| Auto-naprawa lintingu | `make ruff-fix` | `uv run ruff check analiza --fix` |
| Sprawdzanie typów | `make pyright` | `uv run pyright analiza` |
| Uruchomienie testów | `make test` | `uv run pytest analiza` |
| Uruchomienie zadania (np. `03_spike`) | `make run spike` | `uv run python analiza/03_spike/src/main.py` |
| Czyszczenie cache i wyników | `make clean` | `rm -rf .pytest_cache .ruff_cache analiza/*/wyniki/*` |

---

## 5. Hooki Git i CI

Aby zapobiec nadpisywaniu zmian przez różne ustawienia IDE, te same kontrole działają na **3 poziomach**:

1. **Na `git commit` (`pre-commit`)** oraz **na `git push` (`pre-push`)**:
   - `ruff format --check analiza`
   - `ruff check analiza`
   - `pyright analiza`
   - `pytest analiza`
2. **Na wiadomość commita (`commit-msg`)**:
   - `commitizen` wymusza format Conventional Commits (np. `feat: ...`, `fix: ...`, `chore: ...`).
3. **Na GitHub Actions (`.github/workflows/ci.yml`)**:
   - Przy każdym `push` i `pull_request` do `main` uruchamiany jest ten sam zestaw sprawdzeń.

---

## 6. Ustawienia IDE

Repozytorium zawiera gotową konfigurację spójnego formatowania (UTF-8, końce linii `LF`, 4 spacje, długość linii `100`):

- **Uniwersalne**: `.editorconfig`
- **VS Code**: `.vscode/settings.json` (formatowanie i sortowanie importów przez Ruff przy zapisie) oraz `.vscode/extensions.json`
- **PyCharm / IntelliJ**: `.idea/codeStyles/`
