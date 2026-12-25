from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.axes import Axes

KATALOG_DANYCH = Path(__file__).resolve().parent / "dane"

KOLEJNOSC_PRIORITY = ["info", "warn", "err", "crit"]

OKNA_PROBLEMOW = ["SpikeWindow", "FailureWindow", "TrendWindow"]

# wspólny wygląd wykresów we wszystkich zadaniach
KOLOR = "#257de0"
TEKST = "#191919"
TEKST_DRUGI = "#666666"
SIATKA = "#e5e5e5"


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


def liczba(x: float | np.floating) -> str:
    """Liczba całkowita z odstępem tysięcy: 1234567 -> "1 234 567"."""
    return f"{x:,.0f}".replace(",", " ")


def dziesietna(x: float | np.floating, cyfry: int = 1) -> str:
    """Liczba z przecinkiem dziesiętnym: 1644.42 -> "1 644,4"."""
    return f"{x:,.{cyfry}f}".replace(",", " ").replace(".", ",")


def ocena(alarm: pd.Series, prawda: pd.Series) -> dict[str, float]:
    """TP, FP, FN, precision, recall i F1 (slajd 31).

    alarm – wynik metody (bez klucza), prawda – klucz odpowiedzi; obie serie True/False
    dla tych samych jednostek (wierszy, minut, ...).
    """
    alarm, prawda = alarm.astype(bool), prawda.astype(bool)
    tp = int((alarm & prawda).sum())
    fp = int((alarm & ~prawda).sum())
    fn = int((~alarm & prawda).sum())
    precision = tp / (tp + fp) if tp + fp else float("nan")
    recall = tp / (tp + fn) if tp + fn else float("nan")
    f1 = 2 * precision * recall / (precision + recall) if tp else float("nan")
    return {"TP": tp, "FP": fp, "FN": fn, "precision": precision, "recall": recall, "F1": f1}


def wypisz(tytul: str, tabela: pd.DataFrame) -> None:
    """Wypisuje tabelę w terminalu – z tego przepisujemy liczby do wnioski.md."""
    print(f"\n=== {tytul} ===")
    print(tabela.to_string(index=False))


def opisz_osie(ax: Axes, tytul: str, os_x: str, os_y: str) -> None:
    """Tytuł, podpisy osi i stonowane osie – wspólny styl wykresów."""
    ax.set_title(tytul, loc="left", color=TEKST, fontsize=11)
    ax.set_xlabel(os_x, color=TEKST_DRUGI)
    ax.set_ylabel(os_y, color=TEKST_DRUGI)
    ax.tick_params(colors=TEKST_DRUGI)
    for strona in ("top", "right"):
        ax.spines[strona].set_visible(False)
    for strona in ("left", "bottom"):
        ax.spines[strona].set_color(SIATKA)
    ax.set_axisbelow(True)
