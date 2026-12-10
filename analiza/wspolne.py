from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

KATALOG_DANYCH = Path(__file__).resolve().parent / "dane"

KOLEJNOSC_PRIORITY = ["info", "warn", "err", "crit"]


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
            f"Brak pliku {plik}. Uruchom najpierw: python analiza/00_przygotowanie_danych.py"
        )
    return posortuj_kategorie(pd.read_parquet(plik, columns=kolumny))
