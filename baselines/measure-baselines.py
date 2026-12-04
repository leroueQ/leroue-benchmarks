"""Open-baseline benchmark on identical real trades. No Leroue implementation.
Parquet uses scaled Int64 decimals (scale 8), delta integer encoding, no dictionary.
ClickHouse uses Decimal64(8), ordered trade ids, Delta/DoubleDelta + ZSTD(19).
Both reconstruct the canonical JSON exactly for this fixed-scale historical dataset.
"""
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import sys
import time
import pyarrow as pa
import pyarrow.parquet as pq

root = Path(sys.argv[1])
ch = sys.argv[2]
schema = pa.schema([(k, pa.int64()) for k in ["t", "p", "q", "quoteQty", "T"]] + [("m", pa.bool_()), ("M", pa.bool_())])
def scaled(s):
    a, b = s.split(".")
    if len(b) != 8:
        raise ValueError("dataset does not have scale 8")
    return int(a) * 100000000 + int(b)
def decimal(v):
    return f"{v // 100000000}.{v % 100000000:08d}"
def canonical(row):
    r = {"t": row["t"], "p": decimal(row["p"]), "q": decimal(row["q"]), "quoteQty": decimal(row["quoteQty"]), "T": row["T"], "m": row["m"], "M": row["M"]}
    return json.dumps(r, separators=(",", ":")) + "\n"
results = []
for symbol in ["BTCUSDT", "LTCUSDT", "LINKUSDT"]:
    folder = root / (symbol + "-parquet")
    folder.mkdir(exist_ok=True)
    metrics = {"encodeWallMs": 0, "encodeCpuMs": 0, "replayWallMs": 0, "replayCpuMs": 0, "bytes": 0, "files": 0}
    source = hashlib.sha256()
    replay = hashlib.sha256()
    lines = []
    def batch():
        source.update("".join(lines).encode())
        wall, cpu = time.perf_counter(), time.process_time()
        objects = [json.loads(l) for l in lines]
        rows = [{k: scaled(v) if k in ["p", "q", "quoteQty"] else v for k, v in r.items()} for r in objects]
        table = pa.Table.from_pylist(rows, schema=schema)
        target = folder / f'{metrics["files"]:05d}.parquet'
        pq.write_table(table, target, compression="zstd", compression_level=19, use_dictionary=False, column_encoding={k: "DELTA_BINARY_PACKED" for k in ["t", "p", "q", "quoteQty", "T"]}, row_group_size=10000, write_statistics=True)
        metrics["encodeWallMs"] += (time.perf_counter()-wall)*1000
        metrics["encodeCpuMs"] += (time.process_time()-cpu)*1000
        wall, cpu = time.perf_counter(), time.process_time()
        decoded = pq.read_table(target).to_pylist()
        output = "".join(canonical(r) for r in decoded).encode()
        if output != "".join(lines).encode():
            raise ValueError("Parquet replay mismatch")
        replay.update(output)
        metrics["replayWallMs"] += (time.perf_counter()-wall)*1000
        metrics["replayCpuMs"] += (time.process_time()-cpu)*1000
        metrics["bytes"] += target.stat().st_size
        metrics["files"] += 1
        lines.clear()
    with (root / (symbol + ".jsonl")).open() as f:
        for line in f:
            lines.append(line)
            if len(lines) == 10000:
                batch()
    if lines:
        batch()
    if source.digest() != replay.digest():
        raise ValueError("whole-day Parquet mismatch")
    data_path = root / (symbol + "-clickhouse")
    data_path.mkdir(exist_ok=True)
    common = [ch, "local", "--path", str(data_path), "--background_schedule_pool_size", "2", "--background_pool_size", "2", "--background_buffer_flush_schedule_pool_size", "2", "--max_threads", "1", "--max_insert_threads", "1", "--multiquery"]
    cols = "t UInt64 CODEC(DoubleDelta,ZSTD(19)), p Decimal64(8) CODEC(Delta(8),ZSTD(19)), q Decimal64(8) CODEC(Delta(8),ZSTD(19)), quoteQty Decimal64(8) CODEC(Delta(8),ZSTD(19)), T UInt64 CODEC(DoubleDelta,ZSTD(19)), m Bool CODEC(ZSTD(19)), M Bool CODEC(ZSTD(19))"
    query = f"DROP TABLE IF EXISTS trades; CREATE TABLE trades ({cols}) ENGINE=MergeTree ORDER BY t SETTINGS index_granularity=8192,number_of_free_entries_in_pool_to_execute_mutation=0,number_of_free_entries_in_pool_to_lower_max_size_of_merge=0,number_of_free_entries_in_pool_to_execute_optimize_entire_partition=0; INSERT INTO trades SELECT * FROM file('{root}/{symbol}.jsonl', 'JSONEachRow', 't UInt64,p Decimal64(8),q Decimal64(8),quoteQty Decimal64(8),T UInt64,m Bool,M Bool'); OPTIMIZE TABLE trades FINAL; SELECT sum(bytes_on_disk),sum(data_compressed_bytes),sum(rows) FROM system.parts WHERE table='trades' AND active FORMAT JSONEachRow;"
    wall = time.perf_counter()
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    run = subprocess.run(common + ["--query", query], capture_output=True, text=True)
    if run.returncode:
        raise RuntimeError(run.stderr[-6000:])
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    stored = json.loads(run.stdout.strip().splitlines()[-1])
    ch_metrics = {"activePartBytes": int(stored["sum(bytes_on_disk)"]), "compressedColumnBytes": int(stored["sum(data_compressed_bytes)"]), "rows": int(stored["sum(rows)"]), "ingestAndMergeWallMs": (time.perf_counter()-wall)*1000, "ingestAndMergeCpuMs": ((after.ru_utime+after.ru_stime)-(before.ru_utime+before.ru_stime))*1000, "peakProcessRssKiB": after.ru_maxrss}
    # Preserve fixed decimal spelling and original field order, verify the full JSON hash.
    sql = "SELECT concat('{\"t\":',toString(t),',\"p\":\"',toString(p),'\",\"q\":\"',toString(q),'\",\"quoteQty\":\"',toString(quoteQty),'\",\"T\":',toString(T),',\"m\":',if(m,'true','false'),',\"M\":',if(M,'true','false'),'}') FROM trades ORDER BY t FORMAT TabSeparatedRaw"
    target = root / (symbol + "-ch-replay.jsonl")
    wall = time.perf_counter()
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    with target.open("wb") as f:
        run = subprocess.run(common + ["--query", sql], stdout=f, stderr=subprocess.PIPE)
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    if run.returncode:
        raise RuntimeError(run.stderr.decode()[-6000:])
    ch_metrics["replayWallMs"] = (time.perf_counter()-wall)*1000
    ch_metrics["replayCpuMs"] = ((after.ru_utime+after.ru_stime)-(before.ru_utime+before.ru_stime))*1000
    # ClickHouse toString drops trailing zeroes; reconstruct from exact fixed-scale values if needed.
    digest = hashlib.sha256()
    with target.open() as f:
        for l in f:
            obj = json.loads(l)
            for k in ["p", "q", "quoteQty"]:
                a, _, b = obj[k].partition(".")
                obj[k] = a + "." + b.ljust(8, "0")
            digest.update((json.dumps(obj, separators=(",", ":")) + "\n").encode())
    if digest.hexdigest() != hashlib.file_digest((root / (symbol + ".jsonl")).open("rb"), "sha256").hexdigest():
        raise ValueError("ClickHouse replay mismatch")
    input_hash = hashlib.file_digest((root / (symbol + ".jsonl")).open("rb"), "sha256").hexdigest()
    results.append({"symbol": symbol, "parquet": {**metrics, "exact": True, "verifiedCanonicalJsonSha256": input_hash}, "clickhouse": {**ch_metrics, "exact": True, "verifiedCanonicalJsonSha256": input_hash}})
    (root / "baseline-results.json").write_text(json.dumps({"metadata": {"pyarrow": pa.__version__, "clickhouse": subprocess.check_output([ch, "local", "--version"], text=True).strip(), "runs": 1, "method": "Single pass, sequential tools, one ClickHouse query thread. Parquet 10k-row files vs rolling LRA1 files. ClickHouse one merged day-part, including marks/indexes, rather than matching 10k-row files. Ingest/merge and replay subprocess times include startup and disk; not directly comparable to Node in-memory medians. Decimal scale 8 is recorded in schema and restored exactly. Canonical replay formatting is preserved on this dataset, not guaranteed for arbitrary original JSON.", "parquetSchema": "Int64 t,p,q,quoteQty,T; Bool m,M; decimal columns scaled by 1e8. DELTA_BINARY_PACKED, no dictionary, zstd19, statistics enabled", "clickhouseSchema": cols, "peakWholePythonProcessRssKiB": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}, "rows": results}, indent=2))
    print(symbol, metrics["bytes"], ch_metrics["activePartBytes"], flush=True)