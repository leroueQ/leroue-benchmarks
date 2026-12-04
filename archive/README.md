# Leroue Archive — storage, write/restore speed, memory and indexed reads

## Current production archive measurements

- `column-delta-summary.json`: current whole-day, per-market and generated-suite upgrade summaries; current whole-day **net** bytes include the 292-byte profile once.
- `current-real-day-totals.csv`: Fast/3 **11,152,004 B**, Balanced/7 **11,001,224 B**, Dense/19 **10,537,411 B**. Respective savings versus frozen JSON+zstd19 are **11.31%, 12.51%, 16.20%** on the complete measured historical day.
- `current-real-day-markets.csv`: all three presets per market, excluding the shared profile from these market totals.
- `current-competitors.csv`: same-day storage comparisons to JSON+zstd19, JSON+gzip9, tuned Parquet and tuned ClickHouse. Size comparisons are not database query benchmarks.
- `column-delta-real.csv`: all 129 real rolling files × three solid levels = **387 rows**, current/original bytes, exactness and input hashes; indexed Fast bytes are a batch-level field repeated across level rows, **do not sum them three times**. Whole-day indexed Fast is **12,044,934 B net**.
- `column-delta-synthetic.csv`: 90 generated streams × three levels = **270 rows**. Most stock-generated feeds gain little or nothing from the new candidate; zero-saving rows are retained.
- `column-delta-results.csv`: original combined generated/real comparison export, preserved unchanged.
- `column-delta-phases.csv`: **384** measured phase rows: C/Node, current/original, archive/JSON codec, encode/decode, wall/CPU time, original-JSON MB/s, stored bytes, whole-process peak RSS and exactness. Generated feeds use first seed fixtures; real feeds use first 10,000-trade batches.

Current C archive encode begins with existing Live frames and decode returns Live frames. Node includes JSON-to-frame encoding and complete exact JSON replay. Their endpoints are different; do not rank them as if identical. All values and less favourable results are in the CSV and complete report.

## Frozen historical measurements (still included)

- `synthetic-90-results.csv` / `.json`: original dense archive sizes for all 90 generated streams, including JSON+zstd19 and framed-Leroue+zstd19 comparators.
- `synthetic-90-tests.json` and `native-archive-speed.csv`: original generated archive summary and nine native timings (best of five), **not current upgrade timings**.
- `synthetic-presets-indexed.csv` / `.json`: **54** original generated preset/indexed rows, including range100, split/backend timings, exactness and whole-worker peak RAM. Arrow/Parquet export is a supported workflow, not timed in that file. Read individual metadata and fields; absent values are not zero.
- `real-day-baselines.csv` / `.json`: full-day tuned Parquet and ClickHouse sizes, wall/CPU, replay verification hashes, runtime versions/settings, and available process peaks. Single-pass, includes disk/startup/merge; not directly comparable to in-memory first-batch timings. The Python/PyArrow process peak spans its combined study, not isolated per-phase Parquet RAM.

## Format and accounting

LRA1 keeps the smaller compressed split/plain payload at the same zstd level and has a five-byte header. Current column-delta selection also retains the complete original archive on ties or losses. This protects size against the original archive for the same frames/compressor; it does not guarantee a win against JSON, Parquet, ClickHouse, or every input. Default Dense/19 remains; Fast/3 and Balanced/7 are explicit choices. Indexed LRA2 is opt-in and contains independent LRA1 chunks (the study uses 1,000-row chunks), with directory/storage overhead.

Arrow export materialises decoded values, preserving decimal strings; it is not zero-copy access to split buffers. Transform, backend compression and complete JSON replay are distinct measured endpoints. Do not present backend-only speeds as complete export throughput.

Every JSON has an `-all-fields.csv`; use those for metadata and nested values absent from the convenient tables. No proprietary profiles, codec implementation or SDKs are in this folder.