from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

KATALOG_DANYCH = Path(__file__).resolve().parent / "dane"

KOLEJNOSC_PRIORITY = ["info", "warn", "err", "crit"]

OKNA_PROBLEMOW = ["SpikeWindow", "FailureWindow", "TrendWindow"]


def _klucz_naturalny(tekst: str) -> list:
    return [int(c) if c.isdigit() else c.lower() for c in re.split(r"(\d+)", tekst)]


def posortuj_kategorie(df: pd.DataFrame) -> pd.DataFrame:
    for kolumna in df.select_dtypes("category").columns:
        if kolumna == "Priority":
            df[kolumna] = df[kolumna].cat.set_categories(KOLEJNOSC_PRIORITY, ordered=True)
        else:
            kategorie = sorted(df[kolumna].cat.categories, key=_klucz_naturalny)
            df[kolumna] = df[kolumna].cat.reorder_categories(kategorie)
    return df


def wczytaj_dane(probka: bool = True, kolumny: list[str] | None = None) -> pd.DataFrame:
    plik = KATALOG_DANYCH / ("logs_sample.parquet" if probka else "logs.parquet")
    if not plik.exists():
        raise FileNotFoundError(
            f"Brak pliku {plik}. Dane są w repo – zrób git pull (albo odtwórz je wg README)."
        )
    return posortuj_kategorie(pd.read_parquet(plik, columns=kolumny))


def okresy_problemow(df: pd.DataFrame, kolumna: str) -> pd.DataFrame:
    """Zamienia flagę (np. SpikeWindow) na tabelę okresów problemu.

    Okres = ciąg kolejnych wierszy z True. Dla każdego okresu: start, koniec
    (pierwszy i ostatni Timestamp), liczba wierszy i czas trwania.
    df musi być posortowany po Timestamp (tak jak logs.parquet).
    """
    flaga = df[kolumna].astype(bool)
    poczatek = flaga & ~flaga.shift(1, fill_value=False)  # przejście False -> True
    numer = poczatek.cumsum()[flaga]
    okresy = df.loc[flaga, "Timestamp"].groupby(numer).agg(["min", "max", "count"])
    okresy.columns = ["start", "koniec", "wierszy"]
    okresy["czas_trwania"] = okresy["koniec"] - okresy["start"]
    okresy.index = pd.RangeIndex(1, len(okresy) + 1, name="okres")
    return okresy
