from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

import pandas as pd


def _wczytaj_modul() -> ModuleType:
    # folder zaczyna się od cyfry, więc nie da się zrobić zwykłego "import"
    sciezka = Path(__file__).resolve().parents[1] / "src" / "main.py"
    spec = importlib.util.spec_from_file_location("eksploracja_main", sciezka)
    assert spec is not None and spec.loader is not None
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


eksploracja = _wczytaj_modul()


def _dane() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Scenario": pd.Categorical(["UserLogin", "UserLogin", "TechnicalBackground"]),
            "TransactionId": ["t1", "t1", "t2"],
            "CorrelationId": ["c1", "c1", "c2"],
            "Region": ["eu-central", "us-east", None],
            "LatencyMs": [50, 70, 9000],
        }
    )


def test_rodzaj_wiersza() -> None:
    assert list(eksploracja.rodzaj_wiersza(_dane())) == ["biznesowy", "biznesowy", "techniczny"]


def test_porownanie_id_jeden_do_jednego() -> None:
    wynik = eksploracja.porownanie_id(_dane())
    assert wynik["transakcje"] == 2
    assert wynik["jeden_do_jednego"] is True


def test_porownanie_id_kilka_transakcji_w_korelacji() -> None:
    df = _dane().assign(TransactionId=["t1", "t3", "t2"])
    assert eksploracja.porownanie_id(df)["jeden_do_jednego"] is False


def test_rozklad_liczby_i_procenty() -> None:
    wynik = eksploracja.rozklad(_dane(), "Scenario")
    assert list(wynik["Scenario"]) == ["UserLogin", "TechnicalBackground"]
    assert list(wynik["wierszy"]) == [2, 1]
    assert wynik["procent"].sum() == 100


def test_braki_tylko_w_wierszach_technicznych() -> None:
    braki = eksploracja.braki_wg_rodzaju(_dane())
    assert list(braki["kolumna"]) == ["Region"]
    assert braki.loc[0, "techniczny"] == 1
    assert braki.loc[0, "biznesowy"] == 0


def test_tabela_markdown_odstep_tysiecy() -> None:
    tabela = eksploracja.tabela_markdown(pd.DataFrame({"a": [1234567], "b": ["x"]}))
    assert tabela.splitlines()[2] == "| 1 234 567 | x |"


def test_tabela_markdown_przecinek_dziesietny() -> None:
    tabela = eksploracja.tabela_markdown(pd.DataFrame({"a": [1644.4, 97.73, 85.0]}))
    assert [w.strip("| ") for w in tabela.splitlines()[2:]] == ["1 644,4", "97,73", "85"]
