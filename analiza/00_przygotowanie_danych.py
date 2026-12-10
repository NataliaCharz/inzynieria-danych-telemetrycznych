from __future__ import annotations

import argparse
import io
import time
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.csv as pv
import pyarrow.json as pj
import pyarrow.parquet as pq

PROJEKT = Path(__file__).resolve().parent.parent
DOMYSLNY_CSV = PROJEKT / "LogGenerator_PG" / "logs.csv"
KATALOG_DANYCH = PROJEKT / "analiza" / "dane"

SCHEMAT_CSV = {
    "Timestamp": pa.string(),
    "Priority": pa.string(),
    "User": pa.string(),
    "SourceSystem": pa.string(),
    "EventKind": pa.string(),
    "EventCode": pa.int16(),
    "TransactionId": pa.string(),
    "CorrelationId": pa.string(),
    "Description": pa.string(),
    "LatencyMs": pa.int32(),
    "IsAnomaly": pa.int8(),
    "Scenario": pa.string(),
    "AttributesJson": pa.string(),
}

SCHEMAT_JSON = pa.schema(
    [
        ("ScenarioStepIndex", pa.int32()),
        ("ScenarioLocalStep", pa.int32()),
        ("SpikeWindow", pa.bool_()),
        ("FailureWindow", pa.bool_()),
        ("TrendWindow", pa.bool_()),
        ("CpuUsage", pa.float32()),
        ("MemoryUsageMb", pa.int32()),
        ("RequestSizeBytes", pa.int32()),
        ("ResponseSizeBytes", pa.int32()),
        ("Retries", pa.int16()),
        ("SystemRole", pa.string()),
        ("ClusterNode", pa.string()),
        ("Region", pa.string()),
        ("BusinessKey", pa.string()),
        ("DiskQueueLength", pa.int32()),
        ("NetworkErrors", pa.int16()),
        ("LocalQps", pa.float32()),
        ("IsSpikeByLatency", pa.bool_()),
        ("IsSpikeByCpu", pa.bool_()),
        ("IsSpikeByQps", pa.bool_()),
    ]
)

KATEGORIE = [
    "Priority",
    "User",
    "SourceSystem",
    "EventKind",
    "Scenario",
    "SystemRole",
    "ClusterNode",
    "Region",
]


def przetworz_paczke(batch: pa.RecordBatch) -> pa.Table:
    tabela = pa.Table.from_batches([batch])

    json_bajty = "\n".join(tabela["AttributesJson"].to_pylist()).encode("utf-8")
    atrybuty = pj.read_json(
        io.BytesIO(json_bajty),
        parse_options=pj.ParseOptions(
            explicit_schema=SCHEMAT_JSON, unexpected_field_behavior="ignore"
        ),
    )
    tabela = tabela.drop_columns(["AttributesJson"])
    for nazwa in atrybuty.column_names:
        tabela = tabela.append_column(nazwa, atrybuty[nazwa])

    ts = pc.cast(tabela["Timestamp"], pa.timestamp("ns", tz="UTC"))
    ts = pc.cast(ts, pa.timestamp("us", tz="UTC"), safe=False)
    tabela = tabela.set_column(0, "Timestamp", ts)

    # IsAnomaly - bool, tekst - słownik
    i = tabela.column_names.index("IsAnomaly")
    tabela = tabela.set_column(i, "IsAnomaly", pc.equal(tabela["IsAnomaly"], 1))  # type: ignore[attr-defined]
    for nazwa in KATEGORIE:
        i = tabela.column_names.index(nazwa)
        tabela = tabela.set_column(i, nazwa, pc.dictionary_encode(tabela[nazwa]))  # type: ignore[attr-defined]
    return tabela


def maska_probki(tabela: pa.Table, procent: float) -> pa.Array:
    kubelek = pc.cast(pc.utf8_slice_codeunits(tabela["CorrelationId"], 0, 4), pa.string())  # type: ignore[attr-defined]
    wartosci = [int(k, 16) for k in kubelek.to_pylist()]
    return pa.array([w < procent / 100 * 65536 for w in wartosci])


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--csv", type=Path, default=DOMYSLNY_CSV)
    parser.add_argument("--out", type=Path, default=KATALOG_DANYCH)
    parser.add_argument("--sample-pct", type=float, default=2.0)
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    plik_pelny = args.out / "logs.parquet"
    plik_probki = args.out / "logs_sample.parquet"

    czytnik = pv.open_csv(
        args.csv,
        read_options=pv.ReadOptions(block_size=64 << 20),  # paczki po ~64 MB
        parse_options=pv.ParseOptions(delimiter=";", quote_char=False),
        convert_options=pv.ConvertOptions(column_types=SCHEMAT_CSV),
    )

    start = time.time()
    zapis_pelny: pq.ParquetWriter | None = None
    zapis_probki: pq.ParquetWriter | None = None
    wiersze = wiersze_probki = 0
    try:
        for batch in czytnik:
            tabela = przetworz_paczke(batch)
            # słowniki mogą się różnić między paczkami – ujednolicamy schemat zapisu
            tabela = tabela.unify_dictionaries()
            if zapis_pelny is None or zapis_probki is None:
                zapis_pelny = pq.ParquetWriter(plik_pelny, tabela.schema, compression="zstd")
                zapis_probki = pq.ParquetWriter(plik_probki, tabela.schema, compression="zstd")
            zapis_pelny.write_table(tabela)
            probka = tabela.filter(maska_probki(tabela, args.sample_pct))
            zapis_probki.write_table(probka)
            wiersze += tabela.num_rows
            wiersze_probki += probka.num_rows
            print(
                f"\r  przetworzono {wiersze:,} wierszy ({time.time() - start:.0f} s)",
                end="",
                flush=True,
            )
    finally:
        if zapis_pelny is not None:
            zapis_pelny.close()
        if zapis_probki is not None:
            zapis_probki.close()

    def mb(p: Path) -> float:
        return p.stat().st_size / 2**20

    print(f"\nGotowe w {time.time() - start:.0f} s")
    print(f"  {plik_pelny}  – {wiersze:,} wierszy, {mb(plik_pelny):.0f} MB")
    print(f"  {plik_probki} – {wiersze_probki:,} wierszy, {mb(plik_probki):.0f} MB")


if __name__ == "__main__":
    main()
