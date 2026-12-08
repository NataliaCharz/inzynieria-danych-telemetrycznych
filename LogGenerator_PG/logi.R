library(data.table)
library(jsonlite)
library(dplyr)
library(arrow)

# ścieżka do pliku - działa niezależnie od katalogu roboczego (folder projektu albo podfolder LogGenerator_PG)
plik <- if (file.exists("logs.csv")) "logs.csv" else "LogGenerator_PG/logs.csv"

# wczytywanie danych (separator ";")
dt <- fread(plik, sep = ";")
glimpse(dt)

# parsowanie
atr <- fromJSON(dt$AttributesJson[1])

# jedno wywołanie fromJSON na całą kolumnę (sklejoną w tablicę JSON) - wielokrotnie szybsze niż lapply po 1,7 mln wierszy
atr_dt <- as.data.table(fromJSON(paste0("[", paste(dt$AttributesJson, collapse = ","), "]")))
dt <- dt |> cbind(atr_dt)

nrow(dt)

#liczba transakcji
dt |> distinct(TransactionId) |> nrow()

#rozklad po Priority
dt |> count(Priority) |> mutate(p=n/sum(n)*100) |> arrange(desc(n))

hist(
  log10(dt$LatencyMs),
  breaks = 10,
  main = "Latency distribution",
  xlim = c(0, 2000),
  xlab = "log10(Latency [ms])"
)
dt |> filter(LatencyMs>1000 |> nrow())

df <- open_dataset(plik, format = "csv", delim = ";")
glimpse(df)

names(df)

basic_stats <- df |> summarise(
  event_n =
)