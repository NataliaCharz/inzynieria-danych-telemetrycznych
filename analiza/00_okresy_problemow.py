from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from wspolne import KATALOG_DANYCH, OKNA_PROBLEMOW, okresy_problemow, wczytaj_dane

GENERATOR_JSON = Path(__file__).resolve().parent.parent / "LogGenerator_PG" / "generator.json"
PLIK_WYNIKOWY = KATALOG_DANYCH / "okresy_problemow.csv"

PLAN = {
    "SpikeWindow": "ExpectedSpikeWindows",
    "FailureWindow": "ExpectedFailureWindows",
    "TrendWindow": "ExpectedTrendWindows",
}


def main() -> None:
    konfiguracja = json.loads(GENERATOR_JSON.read_text(encoding="utf-8"))
    df = wczytaj_dane(probka=False, kolumny=["Timestamp", *OKNA_PROBLEMOW])

    print(f"Seed = {konfiguracja['Seed']}\n")
    tabele = []
    podsumowanie = []
    for kolumna in OKNA_PROBLEMOW:
        okresy = okresy_problemow(df, kolumna)
        print(f"{kolumna}: {len(okresy)} okresów")
        print(okresy.to_string(), end="\n\n")
        tabele.append(okresy.reset_index().assign(problem=kolumna))
        podsumowanie.append(
            {
                "problem": kolumna,
                "plan (generator.json)": konfiguracja[PLAN[kolumna]],
                "okresów w danych": len(okresy),
                "wierszy": int(okresy["wierszy"].sum()),
            }
        )

    print("Porównanie z planem:")
    print(pd.DataFrame(podsumowanie).to_string(index=False))

    wynik = pd.concat(tabele, ignore_index=True)
    wynik = wynik[["problem", "okres", "start", "koniec", "wierszy", "czas_trwania"]]
    wynik.to_csv(PLIK_WYNIKOWY, index=False, lineterminator="\n")
    print(f"\nZapisano: {PLIK_WYNIKOWY}")


if __name__ == "__main__":
    main()
