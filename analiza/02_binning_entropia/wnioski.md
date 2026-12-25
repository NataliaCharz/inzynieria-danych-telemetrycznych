# Zadanie 5.2 – binning, wariancja, entropia, balance ratio: wnioski

Liczby pochodzą z wyniku kodu `src/main.py` uruchomionego na pełnych danych (`logs.parquet`):
`make run binning_entropia` wypisuje tabele w terminalu i zapisuje wykresy w `wyniki/`.

## Jak liczone

- **Metryki:** `LatencyMs` (czas operacji) i `LocalQps` (zapytania na sekundę) – polecenie podaje
  je jako przykłady.
- **Okresy:** każdy wiersz trafia do jednego okresu według flag generatora: spike
  (`SpikeWindow`), awaria (`FailureWindow`), trend (`TrendWindow`), normalny (żadna flaga).
  Okresy się nie nakładają: normalny 1 494 830, spike 107 376, awaria 7 159, trend 71 583 wierszy.
  Flagi służą tylko do podziału na okresy, które polecenie każe porównać – nic nie jest na ich
  podstawie wykrywane (slajd 4). Anomalie nie są osobnym okresem – zostają w tym, w którym
  wystąpiły.
- **Biny:** 20 przedziałów równych w skali logarytmicznej, **wspólnych dla wszystkich okresów**
  (slajd 22) – granice liczone raz, z całych danych.
- **Wariancja:** wariancja udziałów binów (procent wierszy okresu w binie), w %². Liczona na
  udziałach, a nie na liczbie wierszy, bo okresy mają bardzo różną wielkość (1,5 mln vs 7 tys.),
  a wariancja surowych liczności rośnie z kwadratem liczby wierszy.
- **Entropia** (Shannona): H = −Σ p · log₂(p), w bitach. 0 – wszystko w jednym binie;
  4,32 bit (log₂ 20) – wszystkie biny równe. `entropia / max` to to samo w skali 0–1.
- **Balance ratio:** największy bin podzielony przez najmniejszy niepusty (`max / min`) i przez
  medianę niepustych (`max / mediana`).
- **% w binach normalnych:** jaka część wierszy okresu leży w binach, w których jest co najmniej
  1% wierszy okresu normalnego – czyli ile okresu „wygląda jak normalna praca”.

## Dlaczego skala logarytmiczna

Przy zwykłych, równych przedziałach w najliczniejszym binie jest **99,4%** wierszy (`LatencyMs`)
i **93,6%** (`LocalQps`) – wszystkie okresy problemów zlewają się w jeden słupek.

## LatencyMs – czas operacji

| okres | p50 | p95 | p99 | entropia | najliczniejszy bin | % w binach normalnych |
| --- | --- | --- | --- | --- | --- | --- |
| normalny | 54 ms | 68 ms | 69 ms | 1,13 bit | 61,7% w 51–69 ms | 98,8% |
| spike | 329 ms | 442 ms | 458 ms | 1,62 bit | 47,4% w 328–447 ms | 0% |
| awaria | 1 294 ms | 1 976 ms | 2 038 ms | 2,13 bit | 33,1% w 1 550–2 115 ms | 0% |
| trend | 92 ms | 147 ms | 162 ms | 2,14 bit | 33,5% w 95–129 ms | 22,1% |

Wykres: `wyniki/binning_LatencyMs.png`.

Liczba wierszy w każdym z 20 binów (granice `od`–`do` wspólne dla okresów):

| bin | od | do | normalny | spike | awaria | trend |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 20 | 27,29 | 14 454 | 0 | 0 | 98 |
| 2 | 27,29 | 37,23 | 18 324 | 0 | 0 | 310 |
| 3 | 37,23 | 50,8 | 537 000 | 0 | 0 | 2 833 |
| 4 | 50,8 | 69,31 | 922 034 | 0 | 0 | 12 661 |
| 5 | 69,31 | 94,57 | 0 | 0 | 0 | 21 791 |
| 6 | 94,57 | 129,04 | 0 | 0 | 0 | 23 952 |
| 7 | 129,04 | 176,06 | 0 | 13 | 0 | 9 792 |
| 8 | 176,06 | 240,22 | 0 | 15 773 | 0 | 0 |
| 9 | 240,22 | 327,75 | 0 | 37 249 | 0 | 0 |
| 10 | 327,75 | 447,19 | 0 | 50 935 | 0 | 0 |
| 11 | 447,19 | 610,15 | 0 | 3 204 | 292 | 0 |
| 12 | 610,15 | 832,5 | 0 | 0 | 1 089 | 0 |
| 13 | 832,5 | 1 135,88 | 0 | 0 | 1 491 | 0 |
| 14 | 1 135,88 | 1 549,81 | 0 | 0 | 1 907 | 0 |
| 15 | 1 549,81 | 2 114,58 | 41 | 4 | 2 370 | 3 |
| 16 | 2 114,58 | 2 885,17 | 290 | 14 | 0 | 17 |
| 17 | 2 885,17 | 3 936,57 | 421 | 22 | 2 | 19 |
| 18 | 3 936,57 | 5 371,11 | 542 | 37 | 3 | 26 |
| 19 | 5 371,11 | 7 328,42 | 707 | 45 | 2 | 33 |
| 20 | 7 328,42 | 9 999 | 1 017 | 80 | 3 | 48 |

Wariancja, entropia, balance ratio:

| okres | wierszy | pustych binów | wariancja udziałów [%²] | entropia [bit] | entropia / max | max / min | max / mediana | % w binach normalnych |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| normalny | 1 494 830 | 10 | 229,88 | 1,13 | 0,26 | 22 488,63 | 1 069,65 | 98,83 |
| spike | 107 376 | 9 | 158,91 | 1,62 | 0,37 | 12 733,75 | 1 131,89 | 0 |
| awaria | 7 159 | 11 | 99,37 | 2,13 | 0,49 | 1 185 | 8,12 | 0 |
| trend | 71 583 | 7 | 103,11 | 2,14 | 0,5 | 7 984 | 244,41 | 22,08 |

**Wnioski:**

- Każdy okres ma czas operacji w innym miejscu: normalna praca do ok. 70 ms, spike ok. 330 ms,
  awaria ok. 1,3 s. Spike i awaria **w ogóle nie trafiają** do binów normalnej pracy (0%) – na
  czasie operacji da się je oddzielić zwykłym progiem (zadania 5.3 i 5.5).
- Trend tylko częściowo nakłada się z normalną pracą (22,1% wierszy w binach normalnych) – czas
  rośnie stopniowo, więc progiem złapie się tylko część okresu. Do trendu potrzebna jest regresja
  (zadanie 5.4, slajd 25).
- Normalna praca ma najbardziej skupiony rozkład (entropia 1,13 bit – prawie wszystko w dwóch
  binach 37–69 ms), awaria i trend najbardziej rozproszony (2,13 i 2,14 bit) – w czasie problemów
  czas operacji jest mniej przewidywalny.
- Balance ratio `max / min` jest ogromne (np. 22 489 dla okresu normalnego), bo najrzadsze biny
  mają po kilka wierszy (bardzo długie operacje, 1,5–10 s, często anomalie). Stabilniejszą miarą
  jest `max / mediana`.

## LocalQps – zapytania na sekundę

| okres | p50 | p95 | p99 | entropia | najliczniejszy bin | % w binach normalnych |
| --- | --- | --- | --- | --- | --- | --- |
| normalny | 30 QPS | 48 QPS | 49,6 QPS | 1,97 bit | 43,0% w 29–46 QPS | 99,9% |
| spike | 299,4 QPS | 480,3 QPS | 496,3 QPS | 1,94 bit | 43,8% w 297–474 QPS | 0% |
| awaria | 30 QPS | 48 QPS | 49,6 QPS | 1,95 bit | 43,6% w 29–46 QPS | 99,97% |
| trend | 30 QPS | 48 QPS | 49,6 QPS | 1,97 bit | 43,1% w 29–46 QPS | 99,9% |

Wykres: `wyniki/binning_LocalQps.png`.

Liczba wierszy w każdym z 20 binów (granice `od`–`do` wspólne dla okresów):

| bin | od | do | normalny | spike | awaria | trend |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 0,11 | 0,18 | 31 | 3 | 0 | 0 |
| 2 | 0,18 | 0,28 | 48 | 1 | 0 | 2 |
| 3 | 0,28 | 0,44 | 71 | 2 | 1 | 3 |
| 4 | 0,44 | 0,71 | 130 | 8 | 0 | 5 |
| 5 | 0,71 | 1,12 | 172 | 12 | 0 | 9 |
| 6 | 1,12 | 1,79 | 0 | 0 | 0 | 0 |
| 7 | 1,79 | 2,85 | 0 | 0 | 0 | 0 |
| 8 | 2,85 | 4,53 | 0 | 0 | 0 | 0 |
| 9 | 4,53 | 7,22 | 0 | 0 | 0 | 0 |
| 10 | 7,22 | 11,49 | 55 527 | 0 | 261 | 2 642 |
| 11 | 11,49 | 18,29 | 254 377 | 0 | 1 202 | 12 279 |
| 12 | 18,29 | 29,11 | 403 735 | 0 | 1 936 | 19 281 |
| 13 | 29,11 | 46,34 | 643 324 | 0 | 3 119 | 30 828 |
| 14 | 46,34 | 73,76 | 136 999 | 0 | 639 | 6 510 |
| 15 | 73,76 | 117,41 | 0 | 4 753 | 0 | 0 |
| 16 | 117,41 | 186,89 | 0 | 18 517 | 0 | 0 |
| 17 | 186,89 | 297,48 | 0 | 29 848 | 0 | 0 |
| 18 | 297,48 | 473,53 | 0 | 47 079 | 0 | 0 |
| 19 | 473,53 | 753,77 | 0 | 7 125 | 0 | 0 |
| 20 | 753,77 | 1 199,84 | 416 | 28 | 1 | 24 |

Wariancja, entropia, balance ratio:

| okres | wierszy | pustych binów | wariancja udziałów [%²] | entropia [bit] | entropia / max | max / min | max / mediana | % w binach normalnych |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| normalny | 1 494 830 | 9 | 123,45 | 1,97 | 0,46 | 20 752,39 | 1 546,45 | 99,94 |
| spike | 107 376 | 9 | 127,81 | 1,94 | 0,45 | 47 079 | 1 681,39 | 0 |
| awaria | 7 159 | 13 | 125,22 | 1,95 | 0,45 | 3 119 | 4,88 | 99,97 |
| trend | 71 583 | 10 | 123,54 | 1,97 | 0,46 | 15 414 | 23,13 | 99,94 |

**Wnioski:**

- Spike to ten sam rozkład co normalna praca, tylko przesunięty ok. 10× w górę (mediana 299,4
  zamiast 30 QPS) – i w ogóle nie trafia do binów normalnych (0%). `LocalQps` dobrze oddziela
  spike.
- Awaria i trend mają `LocalQps` identyczne jak normalna praca (te same percentyle, ~100% w binach
  normalnych) – po `LocalQps` ich nie widać.
- **Entropia jest prawie taka sama we wszystkich okresach** (1,94–1,97 bit), choć spike ma
  10× więcej ruchu. Entropia, wariancja i balance ratio mierzą **kształt** rozkładu, a nie jego
  **położenie** – przesunięcia nie widzą. Położenie pokazują percentyle i „% w binach normalnych”.

## Podsumowanie

| problem | widać w `LatencyMs`? | widać w `LocalQps`? |
| --- | --- | --- |
| spike | tak, całkowicie oddzielony | tak, całkowicie oddzielony |
| awaria | tak, całkowicie oddzielona | nie |
| trend | częściowo (22% jak normalna praca) | nie |

Czas operacji jest najlepszą pojedynczą metryką do wykrywania wszystkich trzech problemów;
`LocalQps` pomaga tylko przy spike'u.
