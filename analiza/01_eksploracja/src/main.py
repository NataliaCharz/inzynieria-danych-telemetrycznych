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

from wspolne import wczytaj_dane  # noqa: E402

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


KOLOR = "#257de0"
TEKST = "#191919"
TEKST_DRUGI = "#666666"
SIATKA = "#e5e5e5"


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


def _procent(maska: pd.Series) -> str:
    return _dziesietna(float(maska.mean()) * 100) + "%"


def _dziesietna(x: float | np.floating, cyfry: int = 1) -> str:
    return f"{x:,.{cyfry}f}".replace(",", " ").replace(".", ",")


def wniosek_rozkladu(tabela: pd.DataFrame, kolumna: str) -> str:
    """Jedno zdanie o rozkładzie kolumny kategorycznej (tabela posortowana malejąco)."""
    najczestsza = tabela.iloc[0]
    if najczestsza["procent"] > 50:
        reszta = 100 - najczestsza["procent"]
        return (
            f"{kolumna}: dominuje `{najczestsza[kolumna]}` "
            f"({_dziesietna(najczestsza['procent'], 2)}% wierszy), wszystkie pozostałe wartości "
            f"to razem {_dziesietna(reszta, 2)}%. Rozkład jest mocno niezbalansowany – "
            "nieprawidłowe zdarzenia to ułamek danych, więc przy ocenie metod sama accuracy "
            "nic nie powie (potrzebne precision / recall)."
        )
    bez_technicznych = tabela[tabela[kolumna] != SCENARIUSZ_TECHNICZNY]
    dopisek = (
        f" (bez wierszy technicznych `{SCENARIUSZ_TECHNICZNY}`)"
        if len(bez_technicznych) < len(tabela)
        else ""
    )
    return (
        f"{kolumna}: wartości występują prawie równie często{dopisek} – od "
        f"{_dziesietna(bez_technicznych['procent'].min(), 2)}% do "
        f"{_dziesietna(bez_technicznych['procent'].max(), 2)}% wierszy. Generator losuje je "
        "równomiernie, więc sama liczność tej kolumny nie wskazuje problemu."
    )


def wnioski_histogramow(df: pd.DataFrame) -> dict[str, str]:
    """Jedno zdanie o każdym histogramie (slajd 34) – liczby liczone z danych."""
    lat = df["LatencyMs"].astype(float)
    cpu = df["CpuUsage"].astype(float)
    qps = df["LocalQps"].astype(float)
    mem = df["MemoryUsageMb"].astype(float)
    dysk = df["DiskQueueLength"].astype(float)
    return {
        "LatencyMs": (
            f"{_procent(lat.between(40, 70))} operacji trwa 40–70 ms (normalna praca), ale "
            f"{_procent(lat >= 1000)} trwa co najmniej 1 s, a najdłuższa {_liczba(lat.max())} ms. "
            f"Średnia ({_dziesietna(lat.mean())} ms) jest wyższa od mediany "
            f"({_dziesietna(lat.median())} ms), bo ciągną ją nieliczne bardzo długie operacje – "
            "dlatego czas opisujemy percentylami, a oś X jest logarytmiczna "
            "(na zwykłej długie operacje byłyby niewidoczne)."
        ),
        "CpuUsage": (
            f"{_procent(cpu.between(10, 60, inclusive='left'))} wierszy ma procesor zajęty "
            f"w 10–60%, a {_procent(cpu >= 80)} w 80–100% – to osobna grupa z prawie pustą "
            "przerwą pomiędzy, pasująca do opisu przeciążenia (spike: procesor 80–100%)."
        ),
        "MemoryUsageMb": (
            f"Pamięć rozkłada się prawie równomiernie od ok. {_liczba(mem.quantile(0.01))} "
            f"do ok. {_liczba(mem.quantile(0.99))} MB (1. i 99. percentyl), powyżej 3 000 MB "
            f"jest tylko {_procent(mem > 3000)} wierszy. Nie widać osobnej grupy – sama pamięć "
            "raczej nie wskaże problemów."
        ),
        "LocalQps": (
            f"{_procent(qps < 100)} wierszy ma poniżej 100 QPS (mediana "
            f"{_dziesietna(qps.median())} QPS), a {_procent(qps >= 100)} co najmniej 100 QPS – "
            "kilka razy większy ruch, wyraźnie oddzielona grupa. To w LocalQps, a nie w liczbie "
            "wierszy, widać wzrost ruchu (zadanie 5.3)."
        ),
        "DiskQueueLength": (
            f"Połowa wierszy ma kolejkę dysku do {_liczba(dysk.median())} żądań, 99% do "
            f"{_liczba(dysk.quantile(0.99))}, a maksimum to {_liczba(dysk.max())} – długi ogon "
            "w prawo, dlatego oś Y jest logarytmiczna."
        ),
    }


def tabela_markdown(df: pd.DataFrame) -> str:
    def komorka(wartosc: object) -> str:
        if isinstance(wartosc, (int, np.integer)) and not isinstance(wartosc, bool):
            return f"{wartosc:,}".replace(",", " ")
        if isinstance(wartosc, (float, np.floating)):
            tekst = f"{wartosc:,.2f}".rstrip("0").rstrip(".")
            return tekst.replace(",", " ").replace(".", ",")
        return str(wartosc)

    naglowek = "| " + " | ".join(map(str, df.columns)) + " |"
    linia = "| " + " | ".join("---" for _ in df.columns) + " |"
    wiersze = ["| " + " | ".join(komorka(w) for w in rzad) + " |" for rzad in df.itertuples(False)]
    return "\n".join([naglowek, linia, *wiersze])


def _liczba(x: float | np.floating) -> str:
    return f"{x:,.0f}".replace(",", " ")


def _tysiace(x: float, _: int) -> str:
    return _liczba(x)


def _osie(ax: plt.Axes, tytul: str, os_x: str, os_y: str) -> None:
    ax.set_title(tytul, loc="left", color=TEKST, fontsize=11)
    ax.set_xlabel(os_x, color=TEKST_DRUGI)
    ax.set_ylabel(os_y, color=TEKST_DRUGI)
    ax.tick_params(colors=TEKST_DRUGI)
    for strona in ("top", "right"):
        ax.spines[strona].set_visible(False)
    for strona in ("left", "bottom"):
        ax.spines[strona].set_color(SIATKA)
    ax.set_axisbelow(True)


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
    _osie(ax, tytul, os_x, "liczba wierszy")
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
    _osie(ax, tytul, "liczba wierszy", "")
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
    rodzaj = rodzaj_wiersza(df)
    techniczne = int((rodzaj == "techniczny").sum())
    lat_ms = df["LatencyMs"].astype(float)
    wnioski = wnioski_histogramow(df)
    czesci = [
        "# Zadanie 5.1 – poznaj dane",
        f"Źródło: {zrodlo}. Okres: {poczatek:%Y-%m-%d %H:%M} – {koniec:%Y-%m-%d %H:%M} UTC.",
        "## Podstawowe liczby",
        tabela_markdown(podstawowe_liczby(df)),
        (
            f"**Wniosek:** {_procent(rodzaj == 'biznesowy')} wierszy to kroki operacji "
            f"użytkowników, a {_procent(rodzaj == 'techniczny')} to pomiary techniczne – w analizach "
            "po transakcjach (5.7, 5.8) wiersze techniczne trzeba odfiltrować."
        ),
        "## TransactionId a CorrelationId",
        (
            f"Unikalnych TransactionId: {_liczba(ids['transakcje'])}, "
            f"CorrelationId: {_liczba(ids['korelacje'])}. "
            f"Maksymalnie {ids['max_transakcji_na_korelacje']} transakcja na korelację i "
            f"{ids['max_korelacji_na_transakcje']} korelacja na transakcję – "
            + (
                "relacja 1:1: w tych danych oba identyfikatory niosą tę samą informację "
                "(jedna historia = jedna transakcja)."
                if ids["jeden_do_jednego"]
                else "identyfikatory się różnią: jedna historia obejmuje kilka transakcji."
            )
        ),
        "## Dwa rodzaje wierszy i puste pola",
        (
            f"Wiersze techniczne (`Scenario = {SCENARIUSZ_TECHNICZNY}`, `User = system`) to "
            f"{_liczba(techniczne)} pomiarów systemów (heartbeat), a nie kroki operacji użytkownika – "
            "dlatego nie mają kroku scenariusza ani opisu infrastruktury. Puste pola:"
        ),
        tabela_markdown(braki),
        "## Statystyki metryk",
        "Percentyle: p50 = mediana, p99 = wartość, poniżej której jest 99% wierszy.",
        tabela_markdown(statystyki),
        (
            f"**Wniosek:** średni czas operacji ({_dziesietna(lat_ms.mean())} ms) jest wyższy "
            f"od mediany ({_dziesietna(lat_ms.median())} ms), a p99 wynosi {_liczba(lat_ms.quantile(0.99))} ms – "
            "średnia nie opisuje typowej operacji, dlatego podajemy p50, p95 i p99."
        ),
    ]
    for kolumna, tabela in rozklady.items():
        czesci += [
            f"## Rozkład: {kolumna}",
            tabela_markdown(tabela),
            f"![{kolumna}](rozklad_{kolumna}.png)",
            f"**Wniosek:** {wniosek_rozkladu(tabela, kolumna)}",
        ]
    czesci.append("## Histogramy")
    for kolumna in METRYKI:
        czesci += [f"![{kolumna}](hist_{kolumna}.png)", f"**Wniosek:** {wnioski[kolumna]}"]

    plik_raportu = KATALOG_WYNIKOW / "raport_5_1.md"
    plik_raportu.write_text("\n\n".join(czesci) + "\n", encoding="utf-8", newline="\n")
    print(f"Zapisano raport i wykresy w {KATALOG_WYNIKOW}")


if __name__ == "__main__":
    main()
