# Zadanie 5.3 – wykrywanie spike'ów: wnioski

Liczby pochodzą z wyniku kodu `src/main.py` uruchomionego na pełnych danych (`logs.parquet`):
`make run spike` wypisuje tabele w terminalu i zapisuje wykres w `wyniki/`.

## Jak liczone

- **Bez klucza:** reguły wykrywania (`alarm`) używają tylko metryk (`LatencyMs`, `CpuUsage`,
  `LocalQps`) i czasu. Flagi `IsSpikeBy*` i `SpikeWindow` służą wyłącznie do policzenia TP, FP, FN
  (slajd 32: klucz pojawia się tylko po stronie „prawda”).
- **Metoda progowa** – osobno dla każdego wiersza. Progi liczone z całych danych:
  `> 3 × mediana` oraz `> średnia + 3σ`. Porównanie z flagą generatora dla tej metryki
  (`IsSpikeByLatency`, `IsSpikeByCpu`, `IsSpikeByQps` – polecenie) oraz z `SpikeWindow` (czy wiersz
  jest w okresie spike'u). **Jednostka: wiersz.**
- **Metoda okien** – dane zbite do okien 1 min i 5 min. W każdym oknie: liczba wierszy i mediana
  `LocalQps`. Prawda: ponad połowa wierszy okna ma `SpikeWindow = True` (slajd 32).
  **Jednostka: okno.** Dodatkowo „wykryte okresy” – w ilu z 6 okresów spike'u jest choć jeden alarm.
- **Precision / recall / F1** – wspólna funkcja `ocena()` z `wspolne.py` (slajd 31):
  precision = TP / (TP + FP), recall = TP / (TP + FN), F1 = 2 · P · R / (P + R).

## Metoda progowa (jednostka: wiersz)

| metryka | reguła | próg | porównanie z | TP | FP | FN | precision | recall | F1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| LatencyMs | > 3 × mediana | 168 ms | IsSpikeByLatency | 76 602 | 41 183 | 0 | 0,650 | 1,000 | 0,788 |
| LatencyMs | > 3 × mediana | 168 ms | SpikeWindow | 107 376 | 10 409 | 0 | 0,912 | 1,000 | 0,954 |
| LatencyMs | > średnia + 3σ | 1 009,4 ms | IsSpikeByLatency | 8 264 | 0 | 68 338 | 1,000 | 0,108 | 0,195 |
| LatencyMs | > średnia + 3σ | 1 009,4 ms | SpikeWindow | 202 | 8 062 | 107 174 | 0,024 | 0,002 | 0,003 |
| CpuUsage | > 3 × mediana | 103,5% | IsSpikeByCpu | 0 | 0 | 111 915 | – | 0,000 | – |
| CpuUsage | > 3 × mediana | 103,5% | SpikeWindow | 0 | 0 | 107 376 | – | 0,000 | – |
| CpuUsage | > średnia + 3σ | 94,4% | IsSpikeByCpu | 32 011 | 0 | 79 904 | 1,000 | 0,286 | 0,445 |
| CpuUsage | > średnia + 3σ | 94,4% | SpikeWindow | 30 287 | 1 724 | 77 089 | 0,946 | 0,282 | 0,435 |
| LocalQps | > 3 × mediana | 94,1 QPS | IsSpikeByQps | 107 791 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| LocalQps | > 3 × mediana | 94,1 QPS | SpikeWindow | 107 350 | 441 | 26 | 0,996 | 1,000 | 0,998 |
| LocalQps | > średnia + 3σ | 271,8 QPS | IsSpikeByQps | 61 623 | 0 | 46 168 | 1,000 | 0,572 | 0,727 |
| LocalQps | > średnia + 3σ | 271,8 QPS | SpikeWindow | 61 182 | 441 | 46 194 | 0,993 | 0,570 | 0,724 |

„–” – nie da się policzyć: reguła nie dała ani jednego alarmu (dzielenie przez 0).

**Wnioski:**

- **Najlepsza reguła: `LocalQps > 3 × mediana`** – F1 = 0,998 względem `SpikeWindow`. 441 fałszywych
  alarmów i 26 przegapionych wierszy to w całości anomalie (pojedyncze wiersze z nietypowym
  `LocalQps`), a nie błąd metody.
- **`LatencyMs > 3 × mediana`** łapie cały spike (recall 1,0), ale ma 10 409 fałszywych alarmów:
  7 159 to cała awaria (operacje 0,5–2 s są też powyżej 168 ms), 3 018 to wiersze z okresu
  normalnego (wszystkie to anomalie – operacje trwające 2–10 s), 232 z trendu. Czas operacji rośnie
  w każdym problemie, więc sam nie mówi, **który** to problem.
- **`średnia + 3σ` działa słabo** dla wszystkich metryk: rozkłady są skośne, a nieliczne ogromne
  wartości (do 10 s) zawyżają σ. Dla `LatencyMs` próg wychodzi 1 009 ms – powyżej czasu spike'u
  (ok. 330 ms, zadanie 5.2), więc spike prawie nie jest łapany (recall 0,002). Mediana jest odporna
  na takie wartości.
- **`CpuUsage > 3 × mediana` nie może zadziałać:** próg 103,5% jest powyżej maksimum (100%).
  Mnożnik mediany nie pasuje do metryki ograniczonej z góry.
- **Porównanie z `IsSpikeBy*` jest mylące.** Te flagi to też progi z generatora (`LatencyMs ≥ 300`,
  `CpuUsage ≥ 80`, `LocalQps ≥ 75` – instrukcja, sekcja 4.1), a nie okresy spike'u. Np. dla
  `LatencyMs > 3 × mediana` wychodzi precision 0,65 względem `IsSpikeByLatency`, ale 0,91 względem
  `SpikeWindow`. Właściwą prawdą o spike'u jest `SpikeWindow`.

## Metoda okien czasowych (jednostka: okno)

Typowe okno w spike'u i poza nim (slajd 23):

| okno | okresy | okien | mediana wierszy w oknie | mediana LocalQps |
| --- | --- | --- | --- | --- |
| 1 min | spike | 1 022 | 105 | 299,8 QPS |
| 1 min | poza spike | 14 990 | 105 | 30,0 QPS |
| 5 min | spike | 205 | 526 | 298,7 QPS |
| 5 min | poza spike | 2 998 | 525 | 30,0 QPS |

Wyniki metod:

| okno | metoda | TP | FP | FN | precision | recall | F1 | wykryte okresy |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 min | wierszy w oknie > 2,5 × poprzednie (polecenie) | 0 | 1 | 1 022 | 0,000 | 0,000 | – | 0/6 |
| 1 min | mediana LocalQps > 2,5 × poprzednie | 6 | 0 | 1 016 | 1,000 | 0,006 | 0,012 | 6/6 |
| 1 min | mediana LocalQps > 2,5 × mediana okien | 1 022 | 0 | 0 | 1,000 | 1,000 | 1,000 | 6/6 |
| 5 min | wierszy w oknie > 2,5 × poprzednie (polecenie) | 0 | 0 | 205 | – | 0,000 | – | 0/6 |
| 5 min | mediana LocalQps > 2,5 × poprzednie | 6 | 0 | 199 | 1,000 | 0,029 | 0,057 | 6/6 |
| 5 min | mediana LocalQps > 2,5 × mediana okien | 205 | 0 | 0 | 1,000 | 1,000 | 1,000 | 6/6 |

Wykres: `wyniki/spike_w_czasie.png` – liczba wierszy i mediana `LocalQps` w każdej minucie, szare
tło to okresy spike według klucza.

**Wnioski:**

- **Metoda z polecenia nie działa:** 0 z 6 okresów spike'u. Generator zapisuje zawsze ok. 105
  wierszy na minutę (525 na 5 minut) – w spike'u i poza nim tyle samo (odpowiedź B ze slajdu 23).
  Liczba wpisów w logu nie rośnie razem z ruchem, więc nie ma czego porównywać. W prawdziwym systemie
  więcej ruchu dawałoby więcej logów – to cecha generatora (krytyka danych).
- **Wzrost ruchu widać w `LocalQps`** (slajd 24): mediana ok. 300 QPS w spike'u i 30 QPS poza nim.
- **Ta sama reguła z polecenia na `LocalQps`** („2,5 × więcej niż w poprzednim oknie”) wykrywa
  **początek** każdego z 6 spike'ów (6/6 okresów, 0 fałszywych alarmów), ale nie cały okres
  (recall 0,006): w drugiej minucie spike'u ruch jest już taki jak w pierwszej, więc nie rośnie
  2,5 × względem poprzedniej. Nadaje się do alarmu „zaczął się spike”, nie do oznaczenia jego czasu.
- **Najlepsza metoda: mediana `LocalQps` w oknie > 2,5 × mediana wszystkich okien** (próg ok. 75 QPS)
  – F1 = 1,0 dla okien 1 min i 5 min, wszystkie 6 okresów, 0 fałszywych alarmów. Mediana w oknie
  usuwa pojedyncze anomalie, które przy metodzie na wierszach dawały 441 fałszywych alarmów.

## Podsumowanie

| metoda | jednostka | F1 względem SpikeWindow |
| --- | --- | --- |
| wierszy w oknie > 2,5 × poprzednie (polecenie) | okno 1 min | – (0 trafień) |
| LatencyMs > 3 × mediana | wiersz | 0,954 |
| LocalQps > 3 × mediana | wiersz | 0,998 |
| mediana LocalQps w oknie > 2,5 × mediana okien | okno 1 min / 5 min | 1,000 |

Spike najlepiej wykrywać po `LocalQps`, zbitym do okien czasowych i porównanym z medianą, a nie
po liczbie wpisów w logu.
