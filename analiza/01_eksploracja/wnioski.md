# Zadanie 5.1 – poznaj dane: wnioski

Liczby pochodzą z wyniku kodu `src/main.py` uruchomionego na pełnych danych (`logs.parquet`,
1 680 948 wierszy, 10.11–21.11.2026): `make run eksploracja` wypisuje tabele w terminalu i zapisuje
wykresy w `wyniki/`.

## Podstawowe liczby

- Dane mają **1 680 948 wierszy** i **245 981 transakcji** z **6 systemów**, **10 scenariuszy**
  i od **10 użytkowników**.
- Są **dwa rodzaje wierszy**: 1 639 865 kroków operacji użytkowników (biznesowe, 97,6%) i 41 083
  pomiarów technicznych (heartbeat, `Scenario = TechnicalBackground`, `User = system`, 2,4%).

**Wniosek:** w analizach po transakcjach (5.7, 5.8) wiersze techniczne trzeba odfiltrować – to nie
są kroki operacji użytkownika.

## TransactionId a CorrelationId (slajd 20)

Obu identyfikatorów jest tyle samo (245 981), a każda korelacja ma dokładnie jedną transakcję
i odwrotnie – relacja 1:1.

**Wniosek:** w tych danych oba identyfikatory niosą tę samą informację (jedna historia = jedna
transakcja), choć opis kolumn sugeruje, że korelacja łączy kilka transakcji. Do krytyki danych.

## Puste pola (slajd 20)

Sześć kolumn (`ScenarioStepIndex`, `ScenarioLocalStep`, `SystemRole`, `ClusterNode`, `Region`,
`BusinessKey`) jest pustych we **wszystkich 41 083 wierszach technicznych** i w **żadnym**
biznesowym.

**Wniosek:** puste pola nie są błędem danych – pomiar systemu nie jest krokiem scenariusza, więc
nie ma numeru kroku ani opisu infrastruktury.

## Statystyki metryk (slajd 21)

| metryka | jednostka | średnia | odch. std | min | p50 | p95 | p99 | max |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| LatencyMs | ms | 90,4 | 306,3 | 20 | 56 | 282 | 439 | 9 999 |
| CpuUsage | % | 36,7 | 19,2 | 0 | 34,5 | 85 | 97,2 | 100 |
| MemoryUsageMb | MB | 1 644,4 | 822,1 | 50 | 1 645 | 2 905 | 3 164 | 5 468 |
| LocalQps | QPS | 47,5 | 74,8 | 0,1 | 31,4 | 188,6 | 439 | 1 199,8 |
| DiskQueueLength | liczba żądań | 14,3 | 20,2 | 0 | 10 | 54 | 102 | 455 |

**Wniosek:** średni czas operacji (90,4 ms) jest o ponad połowę wyższy od mediany (56 ms) – ciągną
go nieliczne bardzo długie operacje (do 10 s). Średnia nie opisuje typowej operacji, dlatego
podajemy p50, p95 i p99.

## Rozkłady kolumn tekstowych

### Priority

| Priority | wierszy | procent |
| --- | --- | --- |
| info | 1 642 720 | 97,73 |
| warn | 32 054 | 1,91 |
| err | 3 429 | 0,2 |
| crit | 2 745 | 0,16 |

### EventCode

| EventCode | wierszy | procent |
| --- | --- | --- |
| 200 | 1 602 613 | 95,34 |
| 100 | 40 107 | 2,39 |
| 429 | 31 218 | 1,86 |
| 999 | 3 289 | 0,2 |
| 500 | 2 745 | 0,16 |
| 430 | 836 | 0,05 |
| 998 | 87 | 0,01 |
| 501 | 53 | 0 |

### SourceSystem

| SourceSystem | wierszy | procent |
| --- | --- | --- |
| ApiGateway | 280 652 | 16,7 |
| NotificationService | 280 330 | 16,68 |
| PaymentService | 280 308 | 16,68 |
| AuthService | 280 070 | 16,66 |
| InventoryService | 279 966 | 16,66 |
| OrderService | 279 622 | 16,63 |

### Scenario

| Scenario | wierszy | procent |
| --- | --- | --- |
| PasswordReset | 165 145 | 9,82 |
| StockReservation | 164 672 | 9,8 |
| BulkImport | 164 569 | 9,79 |
| ReportGeneration | 164 506 | 9,79 |
| CheckoutWithTransfer | 163 976 | 9,75 |
| RefundProcessing | 163 934 | 9,75 |
| OrderPlacement | 163 503 | 9,73 |
| CheckoutWithCard | 163 482 | 9,73 |
| EmailConfirmation | 163 451 | 9,72 |
| UserLogin | 162 627 | 9,67 |
| TechnicalBackground | 41 083 | 2,44 |

### EventKind

| EventKind | wierszy | procent |
| --- | --- | --- |
| BusinessAction | 1 602 613 | 95,34 |
| TechnicalMetric | 40 943 | 2,44 |
| Trace | 31 218 | 1,86 |
| Error | 6 174 | 0,37 |

Podsumowanie:

- `Priority`: `info` to 97,73% wierszy; `warn` 1,91%, `err` 0,2%, `crit` 0,16%.
- `EventCode`: `200` to 95,34%, `100` 2,39%; kody problemów (429, 430, 500, 501, 998, 999) razem 2,27%.
- `EventKind`: `BusinessAction` to 95,34%; `Error` tylko 0,37%.
- `SourceSystem`: każdy z 6 systemów ma 16,63–16,70% wierszy.
- `Scenario`: każdy z 10 scenariuszy biznesowych ma 9,67–9,82% wierszy (+ 2,44% technicznych).

**Wniosek:** dane są mocno niezbalansowane – problemy to ok. 2% wierszy. Przy ocenie metod sama
accuracy nic nie powie (model mówiący zawsze „OK” miałby ~98%), potrzebne są precision i recall.
Systemy i scenariusze są losowane równomiernie, więc sama ich liczność nie wskazuje problemu.

## Histogramy

- **Czas operacji** (`hist_LatencyMs.png`, obie osie logarytmiczne): kilka wyraźnych „górek” –
  główna przy 40–70 ms, mniejsze przy ok. 200–450 ms i 0,5–2 s oraz ogon do 10 s. Na zwykłej osi
  wszystko poza pierwszą górką byłoby niewidoczne. Skąd się biorą górki – zadanie 5.2.
- **Procesor** (`hist_CpuUsage.png`): dwie oddzielne grupy – większość wierszy przy 10–55%
  i osobna grupa 80–100%, prawie nic pomiędzy. Grupa 80–100% pasuje do opisu przeciążenia
  (slajd 3: spike – procesor 80–100%).
- **Pamięć** (`hist_MemoryUsageMb.png`): prawie równo od ok. 200 do 3 000 MB, bez osobnej grupy –
  sama pamięć raczej nie wskaże problemów.
- **Zapytania na sekundę** (`hist_LocalQps.png`, obie osie logarytmiczne): większość przy
  ok. 10–50 QPS i osobna grupa ok. 100–500 QPS. To w `LocalQps`, a nie w liczbie wierszy, widać
  wzrost ruchu (slajd 24, zadanie 5.3).
- **Kolejka dysku** (`hist_DiskQueueLength.png`, oś Y logarytmiczna): połowa wierszy ma do 10
  żądań, 99% do 102, maksimum 455 – długi ogon w prawo.
