# Analiza logów – rozwiązania zadań w Pythonie

Rozwiązania zadań z `LogGenerator_PG/Instrukcja_dla_studentow_logi.docx`.
Wszystko w Pythonie (pandas, pyarrow, scikit-learn, matplotlib).

## Start

1. **Dane są już w repo** – nic nie generujesz. Po `git clone` / `git pull` masz:

   | plik | zawartość |
   |---|---|
   | `analiza/dane/logs.parquet` | pełne dane: 1 680 948 wierszy, ~53 MB |
   | `analiza/dane/logs_sample.parquet` | próbka ~2% **całych historii** (po `CorrelationId`), ~33 tys. wierszy |

   | `analiza/dane/okresy_problemow.csv` | tabela okresów spike / awarii / trendu – prawda wzorcowa (patrz niżej) |

   Dane wygenerowano **raz** (10.12.2026) z `LogGenerator_PG/generator.json` (`Seed = 1001`,
   `AnomalyRate = 0.002`) i wszyscy pracujemy na tej samej wersji. Wszystkie liczby w tym README jej dotyczą.
   **Nie generujcie danych ponownie** – patrz *Dlaczego nie generujemy danych u siebie* niżej.

   **Wariant grupy** (prezentacja prowadzącego, slajdy 9–10): `Seed = 1000 + numer grupy`, druga zmiana
   zależy od reszty z dzielenia numeru grupy przez 5. `Seed = 1001` i `AnomalyRate = 0.002` to wariant
   **naszej grupy – grupy 1** (1 : 5 = 0 reszty 1 → `"AnomalyRate": 0.002`).

2. W swoim zadaniu wczytuj dane przez wspólną funkcję:

   ```python
   import sys

   sys.path.append("..")  # skrypt/notebook leży w podfolderze, np. 03_spike/
   from wspolne import wczytaj_dane

   df = wczytaj_dane()  # próbka – do pisania i testowania kodu
   df = wczytaj_dane(probka=False)  # pełne dane – do wyników końcowych
   ```

   W PyCharmie zamiast `sys.path.append` można kliknąć folder `analiza` →
   *Mark Directory as → Sources Root*.

### Dlaczego nie generujemy danych u siebie

Ten sam `generator.json` **nie** daje identycznych logów. Sprawdzone: dwa uruchomienia z tym samym `Seed`
dają identyczne metryki, kody, systemy, scenariusze i `AttributesJson`, ale:

- **`Timestamp` jest inny** – start to „teraz minus 30 dni” (`Program.cs`, linia 281), więc daty zależą
  od dnia uruchomienia; to przesuwa granice okien czasowych w zadaniach 5.3–5.5,
- **`TransactionId` / `CorrelationId` są inne** – losowane przez `Guid.NewGuid()` poza `Seed`
  (linie 681–682, 919–920); to zmienia np. skład próbki,
- **na Macu / Linuksie powstanie więcej wierszy** – generator liczy bajty do 1 GB, a koniec linii ma tam
  1 bajt zamiast 2 (linia 308).

Dlatego dane wygenerowano raz i trzymamy je w repo.

Gdyby trzeba było je odtworzyć (z katalogu projektu; .NET 8 lub nowszy):

```
cd LogGenerator_PG
dotnet run -c Release
cd ..
uv run python analiza/00_przygotowanie_danych.py
uv run python analiza/00_okresy_problemow.py
```

`logs.csv` (1 GB) nie trafia do gita – wystarczą pliki Parquet.

## Okresy problemów – prawda wzorcowa

Druga część kroku 5 z prezentacji prowadzącego (slajdy 17–18, jego `krok2.py`). **Okres** to ciąg
kolejnych wierszy z flagą `True` (`SpikeWindow`, `FailureWindow`, `TrendWindow`). Liczy je
`analiza/00_okresy_problemow.py`, wynik jest w `analiza/dane/okresy_problemow.csv`.
W kodzie zadań: `okresy_problemow(df, "SpikeWindow")` z `wspolne.py`.

| problem | plan w `generator.json` | okresów w danych | długość okresu | wierszy |
| --- | --- | --- | --- | --- |
| spike | 10 | **6** | ~2 h 50 min każdy | 6 × 17 896 |
| awaria | 5 | **1** | 1 h 08 min (16.11, 10:35–11:43 UTC) | 7 159 |
| trend | 5 | **1** | 11 h 24 min (14.11, 14:07 – 15.11, 01:31 UTC) | 71 583 |

To jest **punkt 2 z 10 obowiązkowych w raporcie** – tabelę wklejamy i komentujemy różnicę względem
planu („Expected to plan, nie wynik” – slajd 11). Z tabelą okresów porównujemy wyniki metod
z zadań 5.3–5.8 (precision / recall / F1).

Uwaga: jedna awaria i jeden trend to mało – w 5.4, 5.5 i 5.8 (podział na trening / test w czasie)
trzeba to uwzględnić i opisać w raporcie.

## Struktura

```bash
analiza/
├── 00_przygotowanie_danych.py   CSV → Parquet (uruchomione raz, wynik w dane/)
├── 00_okresy_problemow.py      tabela okresów problemów (prawda wzorcowa)
├── wspolne.py                   wczytaj_dane(), okresy_problemow(), ocena(), wypisz(), styl wykresów
├── dane/                        Parquet + okresy_problemow.csv – w repo, wygenerowane raz
├── 01_eksploracja/              5.1
├── 02_binning_entropia/         5.2
├── 03_spike/                    5.3
├── 04_trendy/                   5.4
├── 05_awarie/                   5.5
├── 06_anomalie/                 5.6
├── 07_rca/                      5.7
├── 08_predykcja/                5.8
├── 09_clustering/               5.9
└── 10_raport/                   5.10 – na końcu, z wyników pozostałych
```

Każde zadanie ma ten sam układ:

| plik | kto go tworzy | co zawiera |
| --- | --- | --- |
| `src/main.py` | kod | **tylko obliczenia**: wypisuje tabele w terminalu (`wypisz()`) i zapisuje wykresy |
| `wyniki/*.png` | generuje `main.py` | wykresy |
| `wnioski.md` | piszemy ręcznie | tabele przepisane z terminala, opis metody i wnioski (slajd 34: sytuacja → co to znaczy → wniosek) |

Liczby w `wnioski.md` przepisujemy z wyniku `make run <zadanie>` – każda liczba w raporcie musi
pochodzić z kodu (slajd 34). Dane są stałe (wygenerowane raz), więc wnioski piszemy raz; jeśli
zmienisz kod zadania, sprawdź, czy liczby w `wnioski.md` dalej się zgadzają. Folder `wyniki/`
(wykresy) trafia do repo, bo korzysta z niego raport końcowy.

### Podział i zależności

```bash
[gotowe] przygotowanie danych + wspolne.py
     │
     ├── A: 5.1–5.2   statystyka opisowa
     ├── B: 5.3–5.5   spike / trend / failure (okna czasowe, progi)     równolegle
     ├── C: 5.6, 5.9  anomalie + K-Means – TEN SAM wektor cech
     └── D: 5.7–5.8   RCA + predykcja – to samo grupowanie po CorrelationId
                      └──► 5.10 na końcu
```

- Precision / recall / F1 liczą bloki B, C i D – zawsze funkcją `ocena(alarm, prawda)` z `wspolne.py`
  (zwraca TP, FP, FN, precision, recall, F1 – slajd 31). Klucz odpowiedzi tylko jako `prawda`.
- Nowe spostrzeżenia o danych dopisujcie do sekcji **Uwagi** poniżej.

## Decyzje podjęte przy przygotowaniu danych

Poniższe ustalenia obowiązują wszystkich – jeśli ktoś chce coś zmienić, zmieniamy to
w `00_przygotowanie_danych.py` / `wspolne.py` i dopisujemy tutaj, a nie u siebie w zadaniu.

### Format i sposób wczytywania

| decyzja | dlaczego |
| --- | --- |
| **Python zamiast R** (`logi.R` usunięty) | jeden język dla całego zespołu; pandas + scikit-learn pokrywają wszystkie zadania |
| **Parquet zamiast CSV** | 53 MB zamiast 1 GB, wczytanie w ~1 s zamiast kilkudziesięciu; typy kolumn zapisane w pliku, więc każdy dostaje to samo |
| **Kompresja `zstd`** | dobry stosunek rozmiaru do szybkości odczytu |
| **Czytanie CSV paczkami po ~64 MB** | generator może zrobić plik do 100 GB – skrypt nie wczytuje całości do pamięci |
| **Jawny schemat kolumn** (CSV i JSON) | każda paczka ma identyczne typy; bez tego typ mógłby zależeć od tego, co akurat trafiło do paczki |
| **Wyłączone cudzysłowy w CSV** (`quote_char=False`) | JSON w ostatniej kolumnie zawiera `"`; separatorem jest `;`, którego w danych nie ma |
| **Dane generowane raz, Parquet w repo** (`analiza/dane/`), `logs.csv` poza gitem | generator nie jest w pełni powtarzalny (daty, ID – patrz *Start*); jedna wspólna wersja = porównywalne wyniki; Parquet ma ~55 MB, CSV 1 GB |

### Kolumny i typy

| decyzja | dlaczego |
| --- | --- |
| **`AttributesJson` rozpakowany na 20 kolumn**, oryginał usunięty | wszystkie zadania potrzebują tych metryk jako zwykłych kolumn; trzymanie obu wersji to podwójny rozmiar |
| **JSON parsowany przez pyarrow** (jednym wywołaniem) | ~8× szybciej niż `json.loads` w pętli Pythona |
| **`Timestamp` → data i czas w UTC, precyzja µs** | w CSV jest 7 cyfr ułamka (100 ns); ostatnią ucinamy – przy evencie co ~0,5 s nie ma to znaczenia, a pandas najlepiej działa na µs/ns |
| **`IsAnomaly` (0/1) → `bool`** | spójnie z flagami z JSON-a (`SpikeWindow`, `IsSpikeBy*`) |
| **Małe typy liczbowe** (`int16`, `int32`, `float32`) | np. `Retries` ma wartości 0–4, `CpuUsage` 2 miejsca po przecinku – mniej pamięci bez utraty informacji |
| **Liczby zostają liczbami** (`EventCode`, `Retries`, …), nawet przy kilku wartościach | na liczbach liczymy średnie, porównujemy `> 0`, wrzucamy je do modeli |
| **Flagi-klucze odpowiedzi zostają w danych** (`*Window`, `IsSpikeBy*`) | potrzebne do liczenia precision / recall – patrz *Uwagi* niżej |

### Kategorie (słownik)

| decyzja | dlaczego |
| --- | --- |
| **Tekst o małej liczbie wartości → `category`**: `Priority`, `User`, `SourceSystem`, `EventKind`, `Scenario`, `SystemRole`, `ClusterNode`, `Region` | słownik wartości zapisany raz, w wierszu tylko numer – np. `SourceSystem` zajmuje 1,6 MB zamiast 34,7 MB; szybsze `groupby` i filtrowanie |
| **Bez słownika dla identyfikatorów i opisów**: `TransactionId`, `CorrelationId`, `Description`, `BusinessKey` | prawie każda wartość jest inna (np. 245 981 różnych `CorrelationId`) – słownik byłby tak duży jak dane |
| **`Priority` uporządkowane według ważności**: `info < warn < err < crit` | to skala, nie lista – działa `df[df.Priority >= "err"]`; kolejność to definicja skali, a nie liczebność (do sortowania po liczbie logów jest `value_counts()`) |
| **Pozostałe kategorie posortowane alfabetycznie**, sortowanie „naturalne” | czytelne tabele i wykresy; `node-10` trafi po `node-9`, nie po `node-1` |
| **Sortowanie w `wczytaj_dane()`, a nie w pliku Parquet** | w pliku słownik ma kolejność pierwszego wystąpienia; generator przy `SystemCount > 7` dopisuje nowe systemy, więc lista wpisana na sztywno mogłaby nie pasować – funkcja sortuje to, co faktycznie jest w danych (na sztywno tylko 4 poziomy `Priority`) |

Przy `groupby` po kolumnie `category` dodawaj `observed=True`, inaczej pojawią się puste grupy.

### Próbka

| decyzja | dlaczego |
| --- | --- |
| **~2% danych** (`--sample-pct`, domyślnie 2) | ~33 tys. wierszy – kod działa w sekundy, a wciąż widać rzadkie zdarzenia |
| **Losowanie po `CorrelationId`, a nie po wierszach** | do próbki trafiają **całe historie** – nadaje się do RCA (5.7) i predykcji sekwencji (5.8); losowanie wierszy porwałoby historie |
| **Deterministyczna** (pierwsze 4 znaki `CorrelationId` jako liczba) | z tych samych danych zawsze ta sama próbka; ponieważ `CorrelationId` są losowe przy generowaniu, identyczną próbkę zapewnia dopiero to, że dane są wspólne (w repo) |

## Uwagi – przeczytaj przed zadaniem

### ⚠️ Klucz odpowiedzi – nie używać jako cech

Te kolumny ustawia generator jako „prawdę”. Służą **tylko do sprawdzania** wyników
(precision / recall / F1), nie do wykrywania ani jako wejście do modeli:

- `SpikeWindow`, `FailureWindow`, `TrendWindow`
- `IsSpikeByLatency`, `IsSpikeByCpu`, `IsSpikeByQps`
- `IsAnomaly` (w 5.6 / 5.9 – to etykieta do porównania)

### ⚠️ Przecieki w predykcji (5.8)

`Priority`, `EventKind`, `EventCode` i `Description` ustawia **ten sam `if`** w generatorze
(`Program.cs`, linie ~704–739 i ~856–890). Każdy kod ma dokładnie jedno priority:

| EventCode | znaczenie | Priority | EventKind | liczba |
|---|---|---|---|---|
| 100 | metryka techniczna OK (heartbeat) | info | TechnicalMetric | 40 107 |
| 200 | akcja biznesowa OK | info | BusinessAction | 1 602 613 |
| 429 | spike load (biznes) | warn | Trace | 31 218 |
| 430 | high QPS spike (metryka) | warn | TechnicalMetric | 836 |
| 500 | failure (biznes) | **crit** | Error | 2 745 |
| 501 | failure / heartbeat failure (metryka) | **err** | Error | 53 |
| 998 | anomalia (metryka) | err | Error | 87 |
| 999 | anomalia (biznes) | err | Error | 3 289 |

Przewidując failure / anomalię z tych kolumn, model „zgaduje” odpowiedź z odpowiedzi.

**`Retries` też jest przeciekiem** (prowadzący wskazuje to wprost – slajd 28). Sprawdzone:
`Retries > 0` ma **100%** wierszy z okresu awarii (7 159 z 7 159), a poza nim **tylko anomalie**
(1 020 wierszy, wszystkie z `IsAnomaly = 1`). Model z `Retries` ma prawie 100% – prowadzący wymaga
pokazania wyniku **z `Retries` i bez niego**.

Do predykcji używajcie pozostałych metryk (`LatencyMs`, `CpuUsage`, `LocalQps`, `MemoryUsageMb`,
`DiskQueueLength`, `NetworkErrors`, rozmiary request / response), systemu, czasu itp. Trenujcie na
wcześniejszej części danych, a testujcie na późniejszej – nie losowo (slajd 28).

`IsAnomaly = 1` ⇔ `EventCode` ∈ {998, 999} – zgadza się co do wiersza.

### Rzeczy, których nie ma w instrukcji `.docx`

- **Dwa rodzaje eventów.** Generator tworzy:
  - eventy biznesowe – scenariusze (`OrderPlacement`, `UserLogin`, …) przechodzące przez kilka systemów,
    wspólny `CorrelationId` dla całej historii;
  - eventy techniczne (heartbeat / metryki) – `User = "system"`, `Scenario = "TechnicalBackground"`,
    kody 100 / 430 / 501 / 998. **Każdy ma własny, losowy `CorrelationId` i `TransactionId`**
    – to pojedyncze wiersze, nie historie. W RCA (5.7) i predykcji sekwencji (5.8) trzeba je odfiltrować
    albo potraktować osobno.
- **Kod 100** – zwykła metryka techniczna, wszystko OK (instrukcja go nie wymienia).
- **Priority dla failure:** instrukcja mówi „crit lub err” – w danych 500 to zawsze `crit`, a 501 zawsze `err`.
- **Wiersze techniczne mają 6 pustych pól** (wszystkie 41 083, w biznesowych braków nie ma):
  `ScenarioStepIndex`, `ScenarioLocalStep` (NaN, dlatego typ `float`), `SystemRole`, `ClusterNode`,
  `Region`, `BusinessKey` – to pomiary systemu, a nie kroki operacji, więc nie mają scenariusza,
  kroków ani opisu infrastruktury. Szczegóły: wynik zadania 5.1.
- **`stats.json` nie zgadza się co do sztuki z kodami.** Anomalia jest losowana na końcu i nadpisuje
  failure / spike, ale licznik failure / spike już został zwiększony. Np. `FailureEvents = 2804`,
  a wierszy z kodem 500 + 501 jest 2798 (`SpikeEvents`: 32 117 vs 32 054 wierszy z 429 + 430). Do sprawdzania używajcie kolumn z danych, nie liczników ze `stats.json`.
  Liczniki `AnomalyEvents`, `SpikeBy*Events`, `TrendEvents` zgadzają się dokładnie.

### Krytyka danych – materiał do raportu

Prowadzący wymaga na końcu raportu sekcji **„Krytyka danych”**: co wygląda nienaturalnie i wynika
z działania generatora (slajd 34). Zebrane do tej pory:

- **„Ten sam seed = te same dane” – nieprawda.** Prezentacja (slajdy 36 i 38) tak twierdzi, ale daty
  i identyfikatory są inne przy każdym uruchomieniu (patrz *Dlaczego nie generujemy danych u siebie*),
  a na Macu / Linuksie powstaje inna liczba wierszy. Sprawdzający nie odtworzy dokładnie naszych
  okien czasowych ani próbki.
- **Stała liczba wierszy na minutę.** Zawsze ok. 105 wierszy / min – w spike'u i poza nim (sprawdzone:
  mediana 105 i 105). W prawdziwym systemie więcej ruchu = więcej logów. Wzrost ruchu widać tylko
  w `LocalQps` (mediana 300 w spike'u, 30 poza nim). Metoda z polecenia 5.3 (minuty z 2,5× większą
  liczbą wpisów) dlatego niczego nie znajdzie – slajd 24.
- **Mniej okresów niż w planie:** 6 / 1 / 1 zamiast 10 / 5 / 5 (spike / awaria / trend).
- **Wszystkie okresy spike mają identyczną długość** – po dokładnie 17 896 wierszy.
- **Etykiety zdradzają odpowiedź:** `Priority`, `EventCode`, `EventKind` jednoznacznie wynikają
  z typu problemu, a `Retries > 0` występuje tylko w awarii i anomaliach.
- **Liczniki w `stats.json` nie zgadzają się z danymi** (anomalia nadpisuje failure / spike po
  zwiększeniu licznika) – patrz wyżej.
- **Eventy techniczne nie tworzą historii** – każdy ma własny, losowy `CorrelationId`.
- **`TransactionId` i `CorrelationId` niosą tę samą informację** – relacja 1:1 (po 245 981 unikalnych,
  każda korelacja ma dokładnie jedną transakcję). Opis kolumn sugeruje, że korelacja łączy kilka
  transakcji – w tych danych tak nie jest (zadanie 5.1, slajd 20).
- **Spike w `LocalQps` to ten sam rozkład przesunięty ~10×** (mediana 299,4 zamiast 30 QPS, entropia
  1,94 vs 1,97 bit), a w awarii i trendzie `LocalQps` ma rozkład identyczny jak w normalnej pracy
  (te same percentyle). W prawdziwym systemie awaria zmienia też ruch (ponowienia, odrzucenia)
  – zadanie 5.2.
- **Czas operacji w różnych okresach się nie nakłada:** w okresie normalnym p99 `LatencyMs` to 69 ms,
  a spike (p50 329 ms) i awaria (p50 1 294 ms) w ogóle nie trafiają do binów normalnej pracy –
  prawdziwe systemy tak ostrych granic nie mają (zadanie 5.2).

Dopisujcie tu kolejne obserwacje z zadań.

### Rozkład danych

- Mocno niezbalansowane: `info` to 98% wierszy, anomalii jest 3 376 (0,2%).
  Przy klasyfikacji (5.8) sama accuracy nic nie mówi – patrzcie na precision / recall / F1.
- Dane obejmują 2026-11-10 – 2026-11-21 (~11 dni), średnio event co 0,5 s.
- Systemy: `ApiGateway`, `AuthService`, `InventoryService`, `NotificationService`, `OrderService`,
  `PaymentService` (`SystemCount = 6` w `generator.json`).

### Wydajność

- Do pisania kodu używajcie próbki, pełne dane dopiero do wyników końcowych.
- `wczytaj_dane(kolumny=[...])` – wczytuje tylko potrzebne kolumny (szybciej, mniej pamięci).
- Unikajcie pętli Pythona po wierszach (`for`, `apply` z `lambda`) – operacje na całych kolumnach
  (`df["LatencyMs"] * 2`, `groupby`, `resample`, `rolling`) są wielokrotnie szybsze.
