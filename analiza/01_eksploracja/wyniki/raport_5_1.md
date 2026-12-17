# Zadanie 5.1 – poznaj dane

Źródło: pełne dane (logs.parquet). Okres: 2026-11-10 15:56 – 2026-11-21 18:47 UTC.

## Podstawowe liczby

| miara | wartość |
| --- | --- |
| wiersze (eventy) | 1 680 948 |
| w tym biznesowe | 1 639 865 |
| w tym techniczne | 41 083 |
| transakcje (unikalne TransactionId) | 245 981 |
| korelacje (unikalne CorrelationId) | 245 981 |
| systemy (SourceSystem) | 6 |
| scenariusze (bez technicznego) | 10 |
| użytkownicy (User) | 10 |

## TransactionId a CorrelationId

Unikalnych TransactionId: 245 981, CorrelationId: 245 981. Maksymalnie 1 transakcja na korelację i 1 korelacja na transakcję – relacja 1:1: w tych danych oba identyfikatory niosą tę samą informację (jedna historia = jedna transakcja).

## Dwa rodzaje wierszy i puste pola

Wiersze techniczne (`Scenario = TechnicalBackground`, `User = system`) to 41 083 pomiarów systemów (heartbeat), a nie kroki operacji użytkownika – dlatego nie mają kroku scenariusza ani opisu infrastruktury. Puste pola:

| kolumna | biznesowy | techniczny |
| --- | --- | --- |
| ScenarioStepIndex | 0 | 41 083 |
| ScenarioLocalStep | 0 | 41 083 |
| SystemRole | 0 | 41 083 |
| ClusterNode | 0 | 41 083 |
| Region | 0 | 41 083 |
| BusinessKey | 0 | 41 083 |

## Statystyki metryk

Percentyle: p50 = mediana, p99 = wartość, poniżej której jest 99% wierszy.

| metryka | średnia | odch. std | min | p50 | p95 | p99 | max |
| --- | --- | --- | --- | --- | --- | --- | --- |
| LatencyMs | 90,4 | 306,3 | 20 | 56 | 282 | 439 | 9 999 |
| CpuUsage | 36,7 | 19,2 | 0 | 34,5 | 85 | 97,2 | 100 |
| MemoryUsageMb | 1 644,4 | 822,1 | 50 | 1 645 | 2 905 | 3 164 | 5 468 |
| LocalQps | 47,5 | 74,8 | 0,1 | 31,4 | 188,6 | 439 | 1 199,8 |
| DiskQueueLength | 14,3 | 20,2 | 0 | 10 | 54 | 102 | 455 |

## Rozkład: Priority

| Priority | wierszy | procent |
| --- | --- | --- |
| info | 1 642 720 | 97,73 |
| warn | 32 054 | 1,91 |
| err | 3 429 | 0,2 |
| crit | 2 745 | 0,16 |

![Priority](rozklad_Priority.png)

## Rozkład: EventCode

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

![EventCode](rozklad_EventCode.png)

## Rozkład: SourceSystem

| SourceSystem | wierszy | procent |
| --- | --- | --- |
| ApiGateway | 280 652 | 16,7 |
| NotificationService | 280 330 | 16,68 |
| PaymentService | 280 308 | 16,68 |
| AuthService | 280 070 | 16,66 |
| InventoryService | 279 966 | 16,66 |
| OrderService | 279 622 | 16,63 |

![SourceSystem](rozklad_SourceSystem.png)

## Rozkład: Scenario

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

![Scenario](rozklad_Scenario.png)

## Rozkład: EventKind

| EventKind | wierszy | procent |
| --- | --- | --- |
| BusinessAction | 1 602 613 | 95,34 |
| TechnicalMetric | 40 943 | 2,44 |
| Trace | 31 218 | 1,86 |
| Error | 6 174 | 0,37 |

![EventKind](rozklad_EventKind.png)

## Histogramy

![LatencyMs](hist_LatencyMs.png)

![CpuUsage](hist_CpuUsage.png)

![MemoryUsageMb](hist_MemoryUsageMb.png)

![LocalQps](hist_LocalQps.png)

![DiskQueueLength](hist_DiskQueueLength.png)
