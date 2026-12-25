"""
Uruchomienie (z katalogu projektu):
    make run spike
    uv run python analiza/03_spike/src/main.py            # pełne dane
    uv run python analiza/03_spike/src/main.py --probka   # szybki test na próbce
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd

ANALIZA = Path(__file__).resolve().parents[2]
if str(ANALIZA) not in sys.path:
    sys.path.insert(0, str(ANALIZA))

from wspolne import KOLOR, SIATKA, TEKST_DRUGI, ocena, opisz_osie, wczytaj_dane, wypisz  # noqa: E402

KATALOG_WYNIKOW = Path(__file__).resolve().parents[1] / "wyniki"

FLAGI = {"LatencyMs": "IsSpikeByLatency", "CpuUsage": "IsSpikeByCpu", "LocalQps": "IsSpikeByQps"}
MNOZNIK_MEDIANY = 3  # spike: wartość > 3 × mediana
K_SIGMA = 3  # spike: wartość > średnia + 3σ
MNOZNIK_OKNA = 2.5  # spike: okno 2,5× większe niż poprzednie (polecenie)
OKNA = ["1min", "5min"]


def progi(wartosci: pd.Series) -> dict[str, float]:
    return {
        f"> {MNOZNIK_MEDIANY} × mediana": MNOZNIK_MEDIANY * float(wartosci.median()),
        f"> średnia + {K_SIGMA}σ": float(wartosci.mean() + K_SIGMA * wartosci.std()),
    }


def metoda_progowa(df: pd.DataFrame) -> pd.DataFrame:
    wiersze = []
    for metryka, flaga in FLAGI.items():
        wartosci = df[metryka].astype(float)
        for regula, prog in progi(wartosci).items():
            alarm = wartosci > prog
            for prawda in (flaga, "SpikeWindow"):
                wiersze.append(
                    {
                        "metryka": metryka,
                        "reguła": regula,
                        "próg": round(prog, 1),
                        "porównanie z": prawda,
                    }
                    | ocena(alarm, df[prawda])
                )
    return pd.DataFrame(wiersze)


def zbij_do_okien(df: pd.DataFrame, okno: str) -> pd.DataFrame:
    okna = (
        df.set_index("Timestamp")
        .resample(okno)
        .agg({"LatencyMs": "count", "LocalQps": "median", "SpikeWindow": "mean"})
    )
    okna.columns = ["wierszy", "LocalQps", "udzial_spike"]
    okna["prawda"] = okna["udzial_spike"] > 0.5
    return okna


def alarm_wzrost(seria: pd.Series, mnoznik: float = MNOZNIK_OKNA) -> pd.Series:
    return seria > mnoznik * seria.shift(1)


def alarm_ponad_mediane(seria: pd.Series, mnoznik: float = MNOZNIK_OKNA) -> pd.Series:
    return seria > mnoznik * seria.median()


def wykryte_okresy(alarm: pd.Series, prawda: pd.Series) -> tuple[int, int]:
    poczatek = prawda & ~prawda.shift(1, fill_value=False)
    numer = poczatek.cumsum()[prawda]
    trafione = alarm[prawda].groupby(numer).any()
    return int(trafione.sum()), len(trafione)


def metoda_okien(df: pd.DataFrame) -> pd.DataFrame:
    wiersze = []
    for okno in OKNA:
        okna = zbij_do_okien(df, okno)
        metody = {
            f"wierszy w oknie > {MNOZNIK_OKNA} × poprzednie (polecenie)": alarm_wzrost(
                okna["wierszy"]
            ),
            f"mediana LocalQps > {MNOZNIK_OKNA} × poprzednie": alarm_wzrost(okna["LocalQps"]),
            f"mediana LocalQps > {MNOZNIK_OKNA} × mediana okien": alarm_ponad_mediane(
                okna["LocalQps"]
            ),
        }
        for nazwa, alarm in metody.items():
            wykryte, wszystkie = wykryte_okresy(alarm, okna["prawda"])
            wiersze.append(
                {"okno": okno, "metoda": nazwa}
                | ocena(alarm, okna["prawda"])
                | {"wykryte okresy": f"{wykryte}/{wszystkie}"}
            )
    return pd.DataFrame(wiersze)


def porownanie_okien(df: pd.DataFrame) -> pd.DataFrame:
    wiersze = []
    for okno in OKNA:
        okna = zbij_do_okien(df, okno)
        for nazwa, maska in (("spike", okna["prawda"]), ("poza spike", ~okna["prawda"])):
            wiersze.append(
                {
                    "okno": okno,
                    "okresy": nazwa,
                    "okien": int(maska.sum()),
                    "mediana wierszy w oknie": float(okna.loc[maska, "wierszy"].median()),
                    "mediana LocalQps": round(float(okna.loc[maska, "LocalQps"].median()), 1),
                }
            )
    return pd.DataFrame(wiersze)


def wykres(minuty: pd.DataFrame, plik: Path) -> None:
    fig, (ax_wiersze, ax_qps) = plt.subplots(2, 1, figsize=(10, 6), sharex=True)
    for ax, kolumna in ((ax_wiersze, "wierszy"), (ax_qps, "LocalQps")):
        ax.plot(minuty.index, minuty[kolumna], color=KOLOR, linewidth=0.6)
        ax.fill_between(
            minuty.index,
            0,
            1,
            where=minuty["prawda"].to_numpy(),
            transform=ax.get_xaxis_transform(),
            color=TEKST_DRUGI,
            alpha=0.15,
            linewidth=0,
        )
        ax.set_ylim(bottom=0)
        ax.grid(axis="y", color=SIATKA, linewidth=1)
    opisz_osie(
        ax_wiersze,
        "Liczba wierszy na minutę",
        "",
        "wierszy na minutę",
    )
    opisz_osie(
        ax_qps,
        "Mediana LocalQps na minutę",
        "czas (UTC)",
        "mediana LocalQps [QPS]",
    )
    fig.suptitle(
        "Spike w czasie (szare tło: okresy spike według klucza)", x=0.01, ha="left", fontsize=12
    )
    fig.tight_layout()
    fig.savefig(plik, dpi=150)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Zadanie 5.3 – wykrywanie spike'ów")
    parser.add_argument("--probka", action="store_true", help="użyj próbki ~2%% zamiast całości")
    args = parser.parse_args()

    kolumny = ["Timestamp", *FLAGI, *FLAGI.values(), "SpikeWindow"]
    df = wczytaj_dane(probka=args.probka, kolumny=kolumny)
    KATALOG_WYNIKOW.mkdir(parents=True, exist_ok=True)
    zrodlo = "próbka ~2% (logs_sample.parquet)" if args.probka else "pełne dane (logs.parquet)"
    print(f"Źródło: {zrodlo}.")

    wypisz("Metoda progowa – jednostka: wiersz", metoda_progowa(df).round(3))
    wypisz("Typowe okno w spike'u i poza nim", porownanie_okien(df))
    wypisz("Metoda okien – jednostka: okno czasowe, prawda: SpikeWindow", metoda_okien(df).round(3))

    wykres(zbij_do_okien(df, "1min"), KATALOG_WYNIKOW / "spike_w_czasie.png")
    print(f"\nZapisano wykresy w {KATALOG_WYNIKOW}")


if __name__ == "__main__":
    main()
