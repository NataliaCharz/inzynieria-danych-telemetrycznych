from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

import numpy as np
import pandas as pd
import pytest


def _wczytaj_modul() -> ModuleType:
    # folder zaczyna się od cyfry, więc nie da się zrobić zwykłego "import"
    sciezka = Path(__file__).resolve().parents[1] / "src" / "main.py"
    spec = importlib.util.spec_from_file_location("binning_main", sciezka)
    assert spec is not None and spec.loader is not None
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


binning = _wczytaj_modul()


def _flagi(spike: list[bool], awaria: list[bool], trend: list[bool]) -> pd.DataFrame:
    return pd.DataFrame({"SpikeWindow": spike, "FailureWindow": awaria, "TrendWindow": trend})


def test_okres_wiersza() -> None:
    df = _flagi([False, True, False, False], [False, False, True, False], [False] * 3 + [True])
    assert list(binning.okres_wiersza(df)) == ["normalny", "spike", "awaria", "trend"]


def test_granice_binow_obejmuja_min_i_max() -> None:
    wartosci = pd.Series([20.0, 55.0, 9999.0])
    granice = binning.granice_binow(wartosci, 20)
    assert len(granice) == 21
    assert granice[0] == 20 and granice[-1] == 9999  # bez błędu zaokrąglenia logspace
    licznosc, _ = np.histogram(wartosci, bins=granice)
    assert licznosc.sum() == 3


def test_granice_binow_wymagaja_dodatnich() -> None:
    with pytest.raises(ValueError, match="dodatnich"):
        binning.granice_binow(pd.Series([0.0, 10.0]))


def test_licznosci_wspolne_granice_dla_okresow() -> None:
    wartosci = pd.Series([1.0, 1.0, 100.0, 100.0])
    okres = binning.okres_wiersza(_flagi([False, False, True, True], [False] * 4, [False] * 4))
    tabela = binning.licznosci(wartosci, okres, np.array([1.0, 10.0, 100.0]))
    assert list(tabela["normalny"]) == [2, 0]
    assert list(tabela["spike"]) == [0, 2]
    assert list(tabela["awaria"]) == [0, 0]


def test_miary_rozkladu_jeden_bin() -> None:
    miary = binning.miary_rozkladu(np.array([10, 0, 0, 0]))
    assert miary["entropia [bit]"] == 0
    assert miary["pustych binów"] == 3
    assert miary["max / min"] == 1


def test_miary_rozkladu_rowne_biny() -> None:
    miary = binning.miary_rozkladu(np.array([5, 5, 5, 5]))
    assert miary["entropia [bit]"] == pytest.approx(2.0)  # log2(4)
    assert miary["entropia / max"] == pytest.approx(1.0)
    assert miary["wariancja udziałów [%²]"] == 0


def test_miary_rozkladu_nie_zaleza_od_liczby_wierszy() -> None:
    male = binning.miary_rozkladu(np.array([1, 3, 6]))
    duze = binning.miary_rozkladu(np.array([100, 300, 600]))
    for klucz in ("wariancja udziałów [%²]", "entropia [bit]", "max / min"):
        assert male[klucz] == pytest.approx(duze[klucz])


def test_miary_rozkladu_pusty_okres() -> None:
    miary = binning.miary_rozkladu(np.array([0, 0]))
    assert miary["wierszy"] == 0
    assert np.isnan(miary["entropia [bit]"])


def test_typowe_biny_i_procent_w_binach_normalnych() -> None:
    tabela = pd.DataFrame(
        {
            "od": [1.0, 10.0],
            "do": [10.0, 100.0],
            "normalny": [1000, 1],
            "spike": [0, 50],
            "awaria": [10, 10],
            "trend": [0, 0],
        },
        index=pd.RangeIndex(1, 3, name="bin"),
    )
    miary = binning.tabela_miar(tabela).set_index("okres")
    assert miary.loc["spike", "% w binach normalnych"] == 0
    assert miary.loc["awaria", "% w binach normalnych"] == 50
    assert np.isnan(miary.loc["trend", "% w binach normalnych"])


def test_najwiekszy_bin_liniowo() -> None:
    wartosci = pd.Series([1.0] * 99 + [1000.0])
    assert binning.najwiekszy_bin_liniowo(wartosci) == 99
