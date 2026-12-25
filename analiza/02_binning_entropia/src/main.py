"""
Uruchomienie (z katalogu projektu):
    make run binning_entropia
    uv run python analiza/02_binning_entropia/src/main.py            # pełne dane
    uv run python analiza/02_binning_entropia/src/main.py --probka   # szybki test na próbce
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ANALIZA = Path(__file__).resolve().parents[2]
if str(ANALIZA) not in sys.path:
    sys.path.insert(0, str(ANALIZA))

from wspolne import (  # noqa: E402
    KOLOR,
    SIATKA,
    dziesietna,
    liczba,
    opisz_osie,
    wczytaj_dane,
    wypisz,
)

KATALOG_WYNIKOW = Path(__file__).resolve().parents[1] / "wyniki"

LICZBA_BINOW = 20
METRYKI = {"LatencyMs": ("czas operacji", "ms"), "LocalQps": ("zapytania na sekundę", "QPS")}
OKRESY = ["normalny", "spike", "awaria", "trend"]
PROG_TYPOWEGO_BINU = 1.0


def okres_wiersza(df: pd.DataFrame) -> pd.Series:
    okres = np.select(
        [df["SpikeWindow"], df["FailureWindow"], df["TrendWindow"]],
        ["spike", "awaria", "trend"],
        default="normalny",
    )
    return pd.Series(pd.Categorical(okres, categories=OKRESY), index=df.index)


def granice_binow(wartosci: pd.Series, liczba_binow: int = LICZBA_BINOW) -> np.ndarray:
    najmniejsza, najwieksza = float(wartosci.min()), float(wartosci.max())
    if najmniejsza <= 0:
        raise ValueError("skala logarytmiczna wymaga wartości dodatnich")
    granice = np.logspace(np.log10(najmniejsza), np.log10(najwieksza), liczba_binow + 1)
    granice[0], granice[-1] = najmniejsza, najwieksza
    return granice


def licznosci(wartosci: pd.Series, okres: pd.Series, granice: np.ndarray) -> pd.DataFrame:
    """Liczba wierszy w każdym binie, osobno dla każdego okresu."""
    kolumny = {}
    for nazwa in OKRESY:
        kolumny[nazwa], _ = np.histogram(wartosci[okres == nazwa], bins=granice)
    tabela = pd.DataFrame(kolumny, index=pd.RangeIndex(1, len(granice), name="bin"))
    tabela.insert(0, "od", granice[:-1])
    tabela.insert(1, "do", granice[1:])
    return tabela


def miary_rozkladu(licznosc: np.ndarray) -> dict[str, float]:
    licznosc = np.asarray(licznosc, dtype=float)
    wierszy = licznosc.sum()
    if wierszy == 0:
        return {"wierszy": 0, "pustych binów": len(licznosc)} | dict.fromkeys(
            [
                "wariancja udziałów [%²]",
                "entropia [bit]",
                "entropia / max",
                "max / min",
                "max / mediana",
            ],
            np.nan,
        )
    udzialy = licznosc / wierszy
    niezerowe = udzialy[udzialy > 0]
    niepuste = licznosc[licznosc > 0]
    entropia = float(-(niezerowe * np.log2(niezerowe)).sum())
    return {
        "wierszy": int(wierszy),
        "pustych binów": int((licznosc == 0).sum()),
        "wariancja udziałów [%²]": float(np.var(udzialy * 100)),
        "entropia [bit]": entropia,
        "entropia / max": entropia / np.log2(len(licznosc)),
        "max / min": float(niepuste.max() / niepuste.min()),
        "max / mediana": float(niepuste.max() / np.median(niepuste)),
    }


def typowe_biny(tabela: pd.DataFrame) -> pd.Series:
    normalny = tabela["normalny"]
    return normalny / normalny.sum() * 100 >= PROG_TYPOWEGO_BINU


def tabela_miar(tabela: pd.DataFrame) -> pd.DataFrame:
    typowe = typowe_biny(tabela)
    wiersze = []
    for nazwa in OKRESY:
        miary = miary_rozkladu(tabela[nazwa].to_numpy())
        suma = tabela[nazwa].sum()
        miary["% w binach normalnych"] = (
            float(tabela.loc[typowe, nazwa].sum() / suma * 100) if suma else np.nan
        )
        wiersze.append({"okres": nazwa} | miary)
    return pd.DataFrame(wiersze)


def percentyle(wartosci: pd.Series, okres: pd.Series) -> pd.DataFrame:
    grupy = wartosci.astype(float).groupby(okres, observed=False)
    wynik = pd.DataFrame(
        {
            "wierszy": grupy.size(),
            "średnia": grupy.mean(),
            "p50": grupy.median(),
            "p95": grupy.quantile(0.95),
            "p99": grupy.quantile(0.99),
        }
    ).round(1)
    wynik.index.name = "okres"
    return wynik.reset_index()


def najwiekszy_bin_liniowo(wartosci: pd.Series, liczba_binow: int = LICZBA_BINOW) -> float:
    licznosc, _ = np.histogram(wartosci, bins=liczba_binow)
    return float(licznosc.max() / licznosc.sum() * 100)


def wykres(tabela: pd.DataFrame, miary: pd.DataFrame, metryka: str, plik: Path) -> None:
    """Małe wykresy (jeden na okres) z tymi samymi przedziałami i tą samą osią Y."""
    opis, jednostka = METRYKI[metryka]
    granice = np.append(tabela["od"].to_numpy(), tabela["do"].iloc[-1])
    entropia = miary.set_index("okres")["entropia [bit]"]
    fig, osie = plt.subplots(len(OKRESY), 1, figsize=(7, 8), sharex=True, sharey=True)
    for ax, nazwa in zip(osie, OKRESY, strict=True):
        suma = tabela[nazwa].sum()
        udzialy = tabela[nazwa] / suma * 100 if suma else tabela[nazwa] * 0
        ax.bar(
            granice[:-1],
            udzialy,
            width=np.diff(granice),
            align="edge",
            color=KOLOR,
            edgecolor="white",
            linewidth=1,
        )
        ax.set_xscale("log")
        ax.grid(axis="y", color=SIATKA, linewidth=1)
        tytul = f"{nazwa}: {liczba(suma)} wierszy, entropia {dziesietna(entropia[nazwa], 2)} bit"
        opisz_osie(ax, tytul, "", "% wierszy okresu")
    osie[-1].set_xlabel(f"{opis} [{jednostka}] – oś logarytmiczna, {LICZBA_BINOW} wspólnych binów")
    fig.suptitle(f"Rozkład {metryka} w okresach", x=0.02, ha="left", fontsize=12)
    fig.tight_layout()
    fig.savefig(plik, dpi=150)
    plt.close(fig)


def oblicz_metryke(df: pd.DataFrame, okres: pd.Series, metryka: str) -> None:
    wartosci = df[metryka].astype(float)
    tabela = licznosci(wartosci, okres, granice_binow(wartosci))
    miary = tabela_miar(tabela)
    wykres(tabela, miary, metryka, KATALOG_WYNIKOW / f"binning_{metryka}.png")

    wypisz(f"{metryka}: percentyle w okresach", percentyle(wartosci, okres))
    wypisz(f"{metryka}: liczba wierszy w binach", tabela.reset_index().round({"od": 2, "do": 2}))
    wypisz(f"{metryka}: wariancja, entropia, balance ratio", miary.round(3))


def main() -> None:
    parser = argparse.ArgumentParser(description="Zadanie 5.2 – binning, wariancja, entropia")
    parser.add_argument("--probka", action="store_true", help="użyj próbki ~2%% zamiast całości")
    args = parser.parse_args()

    kolumny = [*METRYKI, "SpikeWindow", "FailureWindow", "TrendWindow"]
    df = wczytaj_dane(probka=args.probka, kolumny=kolumny)
    KATALOG_WYNIKOW.mkdir(parents=True, exist_ok=True)
    zrodlo = "próbka ~2% (logs_sample.parquet)" if args.probka else "pełne dane (logs.parquet)"
    okres = okres_wiersza(df)

    print(f"Źródło: {zrodlo}.")
    liniowo = pd.DataFrame(
        {
            "metryka": list(METRYKI),
            "% wierszy w najliczniejszym binie": [
                round(najwiekszy_bin_liniowo(df[m].astype(float)), 1) for m in METRYKI
            ],
        }
    )
    wypisz("Najliczniejszy bin przy zwykłych (równych) przedziałach", liniowo)
    for metryka in METRYKI:
        oblicz_metryke(df, okres, metryka)

    print(f"\nZapisano wykresy w {KATALOG_WYNIKOW}")


if __name__ == "__main__":
    main()
