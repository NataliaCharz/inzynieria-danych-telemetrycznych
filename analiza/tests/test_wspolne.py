from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

import wspolne


def test_klucz_naturalny_sortuje_liczbowo() -> None:
    wartosci = ["node-10", "node-2", "node-1"]
    assert sorted(wartosci, key=wspolne._klucz_naturalny) == ["node-1", "node-2", "node-10"]


def test_posortuj_kategorie_priority_i_naturalne() -> None:
    df = pd.DataFrame(
        {
            "Priority": pd.Categorical(["crit", "info", "err", "warn"]),
            "ClusterNode": pd.Categorical(["node-10", "node-2", "node-1", "node-2"]),
        }
    )

    wynik = wspolne.posortuj_kategorie(df)

    assert list(wynik["Priority"].cat.categories) == wspolne.KOLEJNOSC_PRIORITY
    assert wynik["Priority"].cat.ordered is True
    assert list(wynik["ClusterNode"].cat.categories) == ["node-1", "node-2", "node-10"]


def test_okresy_problemow_dwa_okresy() -> None:
    # przykład ze slajdu 17: F F T T T T F F T T F -> 2 okresy
    flagi = [False, False, True, True, True, True, False, False, True, True, False]
    df = pd.DataFrame(
        {
            "Timestamp": pd.date_range("2026-11-10", periods=len(flagi), freq="1min", tz="UTC"),
            "SpikeWindow": flagi,
        }
    )

    okresy = wspolne.okresy_problemow(df, "SpikeWindow")

    assert list(okresy.index) == [1, 2]
    assert list(okresy["wierszy"]) == [4, 2]
    assert okresy.loc[1, "start"] == df.loc[2, "Timestamp"]
    assert okresy.loc[1, "koniec"] == df.loc[5, "Timestamp"]
    assert okresy.loc[2, "czas_trwania"] == pd.Timedelta(minutes=1)


def test_okresy_problemow_okres_na_poczatku_i_brak_okresow() -> None:
    czas = pd.date_range("2026-11-10", periods=3, freq="1min", tz="UTC")
    df = pd.DataFrame({"Timestamp": czas, "A": [True, True, False], "B": [False] * 3})

    assert list(wspolne.okresy_problemow(df, "A")["wierszy"]) == [2]
    assert wspolne.okresy_problemow(df, "B").empty


def test_wczytaj_dane_brak_pliku(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(wspolne, "KATALOG_DANYCH", tmp_path)

    with pytest.raises(FileNotFoundError, match="Brak pliku"):
        wspolne.wczytaj_dane()
