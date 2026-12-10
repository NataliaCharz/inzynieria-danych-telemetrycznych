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


def test_wczytaj_dane_brak_pliku(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(wspolne, "KATALOG_DANYCH", tmp_path)

    with pytest.raises(FileNotFoundError, match="Brak pliku"):
        wspolne.wczytaj_dane()
