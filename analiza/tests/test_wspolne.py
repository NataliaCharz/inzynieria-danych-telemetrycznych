from __future__ import annotations

from pathlib import Path

import numpy as np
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


def test_wypisz(capsys: pytest.CaptureFixture[str]) -> None:
    wspolne.wypisz("Tytuł", pd.DataFrame({"a": [1], "b": ["x"]}))
    wynik = capsys.readouterr().out.splitlines()
    assert wynik[1] == "=== Tytuł ==="
    assert wynik[3].split() == ["1", "x"]


def test_liczba_i_dziesietna() -> None:
    assert wspolne.liczba(1234567.4) == "1 234 567"
    assert wspolne.dziesietna(1644.42) == "1 644,4"
    assert wspolne.dziesietna(0.5, 2) == "0,50"


def test_ocena_przyklad_ze_slajdu_31() -> None:
    # 100 alarmów, 80 prawdziwych, 40 przegapionych problemów
    alarm = pd.Series([True] * 100 + [False] * 40 + [False] * 10)
    prawda = pd.Series([True] * 80 + [False] * 20 + [True] * 40 + [False] * 10)
    wynik = wspolne.ocena(alarm, prawda)
    assert (wynik["TP"], wynik["FP"], wynik["FN"]) == (80, 20, 40)
    assert wynik["precision"] == pytest.approx(0.80)
    assert wynik["recall"] == pytest.approx(80 / 120)
    assert wynik["F1"] == pytest.approx(0.727, abs=0.001)


def test_ocena_brak_alarmow() -> None:
    wynik = wspolne.ocena(pd.Series([False, False]), pd.Series([True, False]))
    assert wynik["TP"] == 0 and wynik["FN"] == 1
    assert np.isnan(wynik["precision"]) and np.isnan(wynik["F1"])
