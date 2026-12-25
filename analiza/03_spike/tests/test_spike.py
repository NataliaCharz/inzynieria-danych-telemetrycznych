from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

import pandas as pd
import pytest


def _wczytaj_modul() -> ModuleType:
    # folder zaczyna się od cyfry, więc nie da się zrobić zwykłego "import"
    sciezka = Path(__file__).resolve().parents[1] / "src" / "main.py"
    spec = importlib.util.spec_from_file_location("spike_main", sciezka)
    assert spec is not None and spec.loader is not None
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


spike = _wczytaj_modul()


def test_progi() -> None:
    wynik = spike.progi(pd.Series([10.0, 20.0, 30.0]))
    assert wynik["> 3 × mediana"] == 60
    assert wynik["> średnia + 3σ"] == pytest.approx(20 + 3 * 10)


def test_zbij_do_okien_prawda_gdy_ponad_polowa_w_spike() -> None:
    df = pd.DataFrame(
        {
            "Timestamp": pd.to_datetime(
                [
                    "2026-11-10 10:00:10",
                    "2026-11-10 10:00:20",
                    "2026-11-10 10:00:30",
                    "2026-11-10 10:01:10",
                    "2026-11-10 10:01:20",
                ],
                utc=True,
            ),
            "LatencyMs": [50, 50, 50, 50, 50],
            "LocalQps": [10.0, 30.0, 20.0, 300.0, 100.0],
            "SpikeWindow": [False, False, True, True, True],
        }
    )
    okna = spike.zbij_do_okien(df, "1min")
    assert list(okna["wierszy"]) == [3, 2]
    assert list(okna["LocalQps"]) == [20.0, 200.0]
    assert list(okna["prawda"]) == [False, True]


def test_alarm_wzrost_porownuje_z_poprzednim_oknem() -> None:
    seria = pd.Series([10.0, 30.0, 40.0, 100.0])
    assert list(spike.alarm_wzrost(seria)) == [False, True, False, False]


def test_alarm_ponad_mediane() -> None:
    seria = pd.Series([10.0, 10.0, 10.0, 30.0])
    assert list(spike.alarm_ponad_mediane(seria)) == [False, False, False, True]


def test_wykryte_okresy() -> None:
    prawda = pd.Series([False, True, True, False, True, True, False])
    alarm = pd.Series([False, False, True, False, False, False, True])
    assert spike.wykryte_okresy(alarm, prawda) == (1, 2)
