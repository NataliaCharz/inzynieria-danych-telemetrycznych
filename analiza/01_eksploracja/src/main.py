"""
Uruchomienie (z katalogu projektu):
    make run eksploracja
    uv run python analiza/01_eksploracja/src/main.py            # pełne dane
    uv run python analiza/01_eksploracja/src/main.py --probka   # szybki test na próbce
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
from matplotlib.ticker import FuncFormatter

ANALIZA = Path(__file__).resolve().parents[2]
if str(ANALIZA) not in sys.path:
    sys.path.insert(0, str(ANALIZA))

from wspolne import (  # noqa: E402
    KOLOR,
    SIATKA,
    TEKST,
    liczba,
    opisz_osie,
    wczytaj_dane,
    wypisz,
)

KATALOG_WYNIKOW = Path(__file__).resolve().parents[1] / "wyniki"

KATEGORIE = ["Priority", "EventCode", "SourceSystem", "Scenario", "EventKind"]
METRYKI = {
    "LatencyMs": "czas operacji [ms]",
    "CpuUsage": "użycie procesora [%]",
    "MemoryUsageMb": "użycie pamięci [MB]",
    "LocalQps": "zapytania na sekundę [QPS]",
    "DiskQueueLength": "długość kolejki dysku [liczba żądań]",
}
SCENARIUSZ_TECHNICZNY = "TechnicalBackground"


def rodzaj_wiersza(df: pd.DataFrame) -> pd.Series:
    techniczny = df["Scenario"].astype(str) == SCENARIUSZ_TECHNICZNY
    return pd.Series(np.where(techniczny, "techniczny", "biznesowy"), index=df.index)


def podstawowe_liczby(df: pd.DataFrame) -> pd.DataFrame:
    rodzaj = rodzaj_wiersza(df)
    liczby = {
        "wiersze (eventy)": len(df),
        "w tym biznesowe": int((rodzaj == "biznesowy").sum()),
        "w tym techniczne": int((rodzaj == "techniczny").sum()),
        "transakcje (unikalne TransactionId)": df["TransactionId"].nunique(),
        "korelacje (unikalne CorrelationId)": df["CorrelationId"].nunique(),
        "systemy (SourceSystem)": df["SourceSystem"].nunique(),
        "scenariusze (bez technicznego)": df.loc[rodzaj == "biznesowy", "Scenario"].nunique(),
        "użytkownicy (User)": df["User"].nunique(),
    }
    return pd.DataFrame({"miara": list(liczby), "wartość": list(liczby.values())})


def porownanie_id(df: pd.DataFrame) -> dict[str, int | bool]:
    tx_na_korelacje = df.groupby("CorrelationId")["TransactionId"].nunique()
    korelacje_na_tx = df.groupby("TransactionId")["CorrelationId"].nunique()
    return {
        "transakcje": df["TransactionId"].nunique(),
        "korelacje": df["CorrelationId"].nunique(),
        "max_transakcji_na_korelacje": int(tx_na_korelacje.max()),
        "max_korelacji_na_transakcje": int(korelacje_na_tx.max()),
        "jeden_do_jednego": bool(tx_na_korelacje.max() == 1 and korelacje_na_tx.max() == 1),
    }


def rozklad(df: pd.DataFrame, kolumna: str) -> pd.DataFrame:
    liczba = df[kolumna].value_counts()
    wynik = pd.DataFrame({kolumna: liczba.index.astype(str), "wierszy": liczba.to_numpy()})
    wynik["procent"] = (wynik["wierszy"] / len(df) * 100).round(2)
    return wynik


def braki_wg_rodzaju(df: pd.DataFrame) -> pd.DataFrame:
    braki = df.isna()
    kolumny = braki.columns[braki.any()]
    tabela = braki[kolumny].groupby(rodzaj_wiersza(df)).sum().T
    tabela.index.name = "kolumna"
    return tabela.reset_index()


def jednostka(kolumna: str) -> str:
    return METRYKI[kolumna].split("[")[1].rstrip("]")


def statystyki_metryk(df: pd.DataFrame, kolumny: list[str]) -> pd.DataFrame:
    opis = df[kolumny].astype(float).describe(percentiles=[0.5, 0.95, 0.99]).T
    opis = opis.rename(columns={"mean": "średnia", "std": "odch. std", "50%": "p50"})
    opis = opis.rename(columns={"95%": "p95", "99%": "p99"})
    opis = opis[["średnia", "odch. std", "min", "p50", "p95", "p99", "max"]].round(1)
    opis.insert(0, "jednostka", [jednostka(k) for k in opis.index])
    opis.index.name = "metryka"
    return opis.reset_index()


def _tysiace(x: float, _: int) -> str:
    return liczba(x)


def histogram(
    seria: pd.Series, tytul: str, os_x: str, plik: Path, log_x: bool = False, log_y: bool = False
) -> None:
    wartosci = seria.dropna().astype(float)
    fig, ax = plt.subplots(figsize=(7, 4))
    if log_x:
        wartosci = wartosci[wartosci > 0]
        przedzialy = np.logspace(np.log10(wartosci.min()), np.log10(wartosci.max()), 50)
        ax.set_xscale("log")
    else:
        przedzialy = np.linspace(wartosci.min(), wartosci.max(), 51)
    ax.hist(wartosci, bins=przedzialy.tolist(), color=KOLOR, edgecolor="white", linewidth=0.5)
    if log_y:
        ax.set_yscale("log")
    if log_x and log_y:
        tytul += " (obie osie logarytmiczne)"
    elif log_x or log_y:
        tytul += f" (oś {'X' if log_x else 'Y'} logarytmiczna)"
    ax.yaxis.set_major_formatter(FuncFormatter(_tysiace))
    ax.grid(axis="y", color=SIATKA, linewidth=1)
    opisz_osie(ax, tytul, os_x, "liczba wierszy")
    fig.tight_layout()
    fig.savefig(plik, dpi=150)
    plt.close(fig)


def wykres_rozkladu(tabela: pd.DataFrame, kolumna: str, plik: Path, log_x: bool) -> None:
    tabela = tabela.iloc[::-1]  # najczęstsza wartość na górze
    fig, ax = plt.subplots(figsize=(7, 0.4 * len(tabela) + 1.2))
    ax.barh(tabela[kolumna], tabela["wierszy"], height=0.6, color=KOLOR)
    for y, wartosc in enumerate(tabela["wierszy"]):
        ax.text(wartosc, y, " " + _tysiace(wartosc, 0), va="center", color=TEKST, fontsize=8)
    tytul = f"Liczba wierszy według {kolumna}"
    if log_x:
        ax.set_xscale("log")
        tytul += " (oś X logarytmiczna)"
    else:
        ax.xaxis.set_major_formatter(FuncFormatter(_tysiace))
    ax.set_xlim(right=ax.get_xlim()[1] * (3 if log_x else 1.15))  # miejsce na etykiety
    ax.grid(axis="x", color=SIATKA, linewidth=1)
    opisz_osie(ax, tytul, "liczba wierszy", "")
    fig.tight_layout()
    fig.savefig(plik, dpi=150)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Zadanie 5.1 – eksploracja danych")
    parser.add_argument("--probka", action="store_true", help="użyj próbki ~2%% zamiast całości")
    args = parser.parse_args()

    df = wczytaj_dane(probka=args.probka)
    KATALOG_WYNIKOW.mkdir(parents=True, exist_ok=True)
    zrodlo = "próbka ~2% (logs_sample.parquet)" if args.probka else "pełne dane (logs.parquet)"

    ids = porownanie_id(df)
    rozklady = {kolumna: rozklad(df, kolumna) for kolumna in KATEGORIE}
    statystyki = statystyki_metryk(df, list(METRYKI))
    braki = braki_wg_rodzaju(df)

    for kolumna, tabela in rozklady.items():
        niezbalansowana = tabela["procent"].max() > 50
        wykres_rozkladu(
            tabela, kolumna, KATALOG_WYNIKOW / f"rozklad_{kolumna}.png", niezbalansowana
        )
    for kolumna, opis in METRYKI.items():
        log_x = kolumna in ("LatencyMs", "LocalQps")
        log_y = kolumna in ("LatencyMs", "LocalQps", "DiskQueueLength")
        tytul = f"Rozkład: {opis.split(' [')[0]}"
        plik = KATALOG_WYNIKOW / f"hist_{kolumna}.png"
        histogram(df[kolumna], tytul, opis, plik, log_x=log_x, log_y=log_y)

    poczatek, koniec = df["Timestamp"].min(), df["Timestamp"].max()
    tabela_id = pd.DataFrame(
        {
            "miara": [
                "unikalne TransactionId",
                "unikalne CorrelationId",
                "najwięcej transakcji w jednej korelacji",
                "najwięcej korelacji w jednej transakcji",
                "relacja 1:1",
            ],
            "wartość": [
                ids["transakcje"],
                ids["korelacje"],
                ids["max_transakcji_na_korelacje"],
                ids["max_korelacji_na_transakcje"],
                "tak" if ids["jeden_do_jednego"] else "nie",
            ],
        }
    )
    print(f"Źródło: {zrodlo}. Okres: {poczatek:%Y-%m-%d %H:%M} – {koniec:%Y-%m-%d %H:%M} UTC.")
    wypisz("Podstawowe liczby", podstawowe_liczby(df))
    wypisz("TransactionId a CorrelationId", tabela_id)
    wypisz("Puste pola według rodzaju wiersza", braki)
    wypisz("Statystyki metryk", statystyki)
    for kolumna, tabela in rozklady.items():
        wypisz(f"Rozkład: {kolumna}", tabela)
    print(f"\nZapisano wykresy w {KATALOG_WYNIKOW}")


if __name__ == "__main__":
    main()
