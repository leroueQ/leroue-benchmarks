# Leroue Benchmarks — Live Speed, Archive Storage and the Complete Flow

Measured, reproducible benchmarks for **Leroue**, the lossless codec for financial market data.
Website: [leroue.com](https://leroue.com) · [Benchmarks](https://leroue.com/benchmarks) · [Live speed test](https://leroue.com/speed-test)

**Complete public evidence release:** Live + Archive + real-day flow together, with all original JSON results preserved, complete CSV exports, current and historical measurements clearly separated, and SHA-256 checksums. No proprietary SDKs, generated profiles, licence keys or private operator instructions are included.

**Start here:** [Complete results](BENCHMARK-RESULTS.md) · [CSV directory](CSV-INDEX.md) · [Methodology and limits](METHODOLOGY.md) · [Contributing](CONTRIBUTING.md).

This is a results/inspection repository. Anyone can inspect the measurements and run the open competitor-baseline scripts; rerunning Leroue itself requires a licensed SDK. These are existing frozen measurements, not newly rerun benchmarks.

---

## What is Leroue?

Leroue replaces verbose JSON market feeds (trades, quotes, order-book updates, tickers) with compact, feed-specific binary frames, and stores history in a column-split archive. Every price, quantity, timestamp and flag is restored exactly — no rounding, no lost decimals.

One feed profile and one licence give you two modes. Use either on its own, or both as one complete flow:

| Mode | Built for | Headline (real exchange trades) |
|---|---|---|
| **Leroue Live** — speed first | Wire, shared memory, trading and risk systems | **42 ns** native C field reads — **over 4× faster than yyjson**; **74–78% less bandwidth** (3.9–4.5× smaller) with **no block-buffering delay** |
| **Leroue Archive (LSplit)** — storage first | Tick history, end-of-day files, compliance copies, research | **9.7% smaller than ClickHouse**, **18.3% smaller than Parquet**, **16.2% smaller than JSON + zstd-19** |
| **Complete flow** — Live → Archive → Replay | Firms that trade on the feed and keep its history | Receive and read at 42 ns, roll straight into archive, restore at **1.24–1.31 GB/s** back into Live frames |

### Choose the archive preset that suits you

| Preset | Best for | Measured highlight (native C, 10,000 real BTCUSDT trades) |
|---|---|---|
| **Fast** (level 3) | Rolling files during the trading day | Writes at **50.5 MB/s** in about **5.6 MiB** of memory — and still smaller than ClickHouse, Parquet and JSON + zstd-19 on the full day |
| **Balanced** (level 7) | Daily tick archives | Writes at **41.9 MB/s**, smaller again than Fast |
| **Dense** (level 19) | Cold storage, audit and compliance | **2.8× faster writes** than JSON + zstd-19 (10.5 vs 3.7 MB/s) with **64% less memory** (13.1 vs 36.1 MiB), and the smallest files |
| **Indexed** (opt-in) | Reading selected rows or time windows | Independent 1,000-message chunks behind a small directory, so a range opens only the chunks it needs |

---

## Advantages at a glance

**Live**
- **Over 4× faster reads than yyjson:** all seven trade fields read in **42.6–43.5 ns** vs **176.3–181.1 ns** for yyjson, one of the fastest C JSON parsers.
- **74–78% less bandwidth:** live messages **3.9–4.5× smaller** than JSON.
- **No batching delay:** every message is encoded and read on its own.
- **No allocation on the read path** and exact decimals on every field.

**Archive**
- **All three solid presets are smaller than the four frozen storage baselines on the measured whole day:** Dense **9.7% smaller than ClickHouse**, **18.3% smaller than tuned Parquet**, **16.2% smaller than JSON + zstd-19**, **38.3% smaller than JSON + gzip-9**. This does not include every indexed configuration or every historical file.
- **Fast is smaller too:** 4.4% below ClickHouse, 13.5% below Parquet, 11.3% below JSON + zstd-19.
- **14.1× smaller than the raw feed** (148.94 MB → 10.54 MB), and **67.9% smaller than the Live stream itself**.
- **2.8× faster Dense writes with 64% less memory** than JSON + zstd-19.
- **1.24–1.31 GB/s restore in about 3 MiB**, returning frames ready for 42 ns reads.
- **Smallest stored form in every market tested** (BTCUSDT, LTCUSDT, LINKUSDT).
- **Winner selection:** each file retains the smaller complete split/plain compressed archive payload at the same level, and the upgrade retains the original complete archive on ties. The LRA1 container has a five-byte header; this is not a guarantee against JSON+zstd or every competitor.
- **Node.js, Python and C** all restore each other's archives exactly; Python exports to **Apache Arrow and Parquet** with exact decimal strings.

---

## The dataset: a complete real trading day

- Official **Binance Vision** spot trades for **BTCUSDT, LTCUSDT and LINKUSDT**, **1 January 2024 UTC** — **1,278,589 trades**.
- All seven fields kept: trade id, price, quantity, quote quantity, timestamp, buyer-maker flag, best-match flag. Every decimal digit kept; no events invented.
- Processed as **129 rolling files of 10,000 trades**. Source checksums are in `flow/sources.json`.
- **Every trade restored exactly**; whole-day counts and SHA-256 hashes match.

---

## 1. Live speed results

Native C, reading all seven fields of every trade (median of three passes):

| Market | Trades | yyjson | **Leroue Live** | **Faster** |
|---|---:|---:|---:|---:|
| BTCUSDT | 1,114,623 | 178.5 ns | **42.7 ns** | **4.2×** |
| LTCUSDT | 65,631 | 181.1 ns | **42.6 ns** | **4.2×** |
| LINKUSDT | 98,335 | 176.3 ns | **43.5 ns** | **4.1×** |

| Live size, full day | Size | vs raw JSON |
|---|---:|---:|
| Raw JSON | 148.94 MB | — |
| **Leroue Live payload** | **32.79 MB** | **78.0% smaller (4.5×)** |
| **Leroue Live with frame boundaries** | **37.91 MB** | **74.5% smaller (3.9×)** |

---

## 2. Archive results

### Full-day storage (1,278,589 trades; Leroue includes its 292-byte shared profile once)

| Stored as | Size | **Leroue Fast · 11.15 MB** | **Leroue Balanced · 11.00 MB** | **Leroue Dense · 10.54 MB** |
|---|---:|---:|---:|---:|
| ClickHouse, tuned zstd-19 | 11.66 MB | **4.4% smaller** | **5.7% smaller** | **9.7% smaller** |
| JSON + zstd-19 | 12.57 MB | **11.3% smaller** | **12.5% smaller** | **16.2% smaller** |
| Parquet + zstd-19, tuned | 12.89 MB | **13.5% smaller** | **14.7% smaller** | **18.3% smaller** |
| JSON + gzip-9 | 17.09 MB | **34.7% smaller** | **35.6% smaller** | **38.3% smaller** |
| Leroue Live stream (not archived) | 32.79 MB | **66.0% smaller** | **66.5% smaller** | **67.9% smaller** |
| Raw JSON | 148.94 MB | **13.4× smaller** | **13.5× smaller** | **14.1× smaller** |

### By market (archive bytes, before the shared profile)

| Market | JSON + zstd-19 | Parquet, tuned | ClickHouse, tuned | **Leroue Fast** | **Leroue Dense** |
|---|---:|---:|---:|---:|---:|
| BTCUSDT | 10.83 MB | 11.08 MB | 9.85 MB | **9.46 MB** | **8.91 MB** |
| LTCUSDT | 0.722 MB | 0.725 MB | 0.738 MB | **0.689 MB** | **0.662 MB** |
| LINKUSDT | 1.022 MB | 1.091 MB | 1.077 MB | **1.002 MB** | **0.967 MB** |

### Write speed and memory (native C, first 10,000 BTCUSDT trades)

| Engine | Write speed | Peak memory | Stored |
|---|---:|---:|---:|
| JSON + zstd-19 | 3.7 MB/s | 36.1 MiB | 100.9 KB |
| **Leroue Fast** | **50.5 MB/s** | **5.6 MiB** | **87.2 KB** |
| **Leroue Balanced** | **41.9 MB/s** | **9.8 MiB** | **86.2 KB** |
| **Leroue Dense** | **10.5 MB/s** | **13.1 MiB** | **82.8 KB** |

| Leroue restore | Speed | Peak memory |
|---|---:|---:|
| Fast | **1,304 MB/s** | 3.2 MiB |
| Balanced | **1,313 MB/s** | 3.3 MiB |
| Dense | **1,242 MB/s** | 3.1 MiB |

**Dense vs JSON + zstd-19:** 2.8× faster to write, 64% less memory, 18% smaller on this file.

---

## 3. The complete flow

```text
 Exchange feed
      |
      v
 1. RECEIVE   Live frames, 3.9-4.5x smaller than JSON, no batching delay
      |
      v
 2. ACT       native C reads every field in ~42 ns, over 4x faster than yyjson
      |
      v
 3. ROLL      every 10,000 messages into an independent archive file
      |
      v
 4. STORE     Fast / Balanced / Dense, or Indexed for range reads
              Dense: 9.7% < ClickHouse, 18.3% < Parquet, 16.2% < JSON + zstd-19
      |
      v
 5. REPLAY    1.24-1.31 GB/s back to Live frames, exact original JSON,
              or Arrow / Parquet for analytics
```

1. **Receive:** each feed runs one ordered Live session; sender and receiver share the profile.
2. **Act:** your execution, risk or monitoring code reads exact fields straight from the frame.
3. **Roll:** history is cut into independent files so any file opens on its own.
4. **Store:** LSplit puts each field in its own column (ids, timestamps, prices, quantities), then compresses. Each file keeps whichever compressed form is smaller.
5. **Replay:** restore a whole day, a row range or a time window, in Node.js, Python or C.

Measured on this day: every trade restored exactly in Live, in every archive preset and in indexed range reads.

---

## 4. Nine feed formats

Leroue ships layouts for nine venue formats: Binance trades, best bid/ask and order-book updates, Coinbase matches and ticker, OANDA FX pricing, Bybit perpetual trades, OKX trades and Alpaca US stock trades. All nine were checked with the current archive on 90 generated streams of 10,000 messages at every preset: every message restored exactly, and no file grew. Results are in `archive/column-delta-synthetic.json` and `live/`. Your own feed will have its own numbers — send a sample for a measured pilot.

---

## Repository layout

| Folder | Contents |
|---|---|
| `live/` | Native C read benchmarks and nine-format live results |
| `archive/` | Full-day archive results, per-market and per-file rows, speed and memory phases, competitor baselines |
| `flow/` | Real-day per-batch results, native read results, summary and source checksums |
| `baselines/` | Open scripts to rebuild the dataset and measure Parquet and ClickHouse yourself |

Each result folder includes its own README. Every source JSON has a matching `-all-fields.csv`, preserving all scalar values (including metadata, hashes and historical totals), in addition to convenient measurement tables. Current results use `archive/column-delta-*` and `archive/current-*`; `flow/summary.json` and its CSVs preserve the **original pre-upgrade** study. Do not substitute those older totals for the current headline.

### Inspect and verify without installing anything

Unzip, open the `Leroue-Benchmarks` folder, and run with Python 3.11 or newer:

```bash
python3 inspect-benchmarks.py --verify
python3 inspect-benchmarks.py --report
```

The first command verifies all included files; the second prints the headline tables and regenerates `BENCHMARK-RESULTS.md`, including all 384 phase rows. To regenerate spreadsheet exports, run `python3 inspect-benchmarks.py --export`. Do not modify frozen JSON or uploaded result rows. Spreadsheet programs can open the CSVs directly; preserve hashes and long ids as text.

## Reproduce the competitor baselines

```bash
python3 -m pip install pyarrow zstandard
python3 baselines/prepare-data.py /path/to/scratch
python3 baselines/measure-baselines.py /path/to/scratch /path/to/clickhouse
```

**Before those commands:** create a scratch folder outside this repository, download the three source ZIPs listed in `flow/sources.json`, save them as `BTCUSDT.zip`, `LTCUSDT.zip` and `LINKUSDT.zip` in that folder, and check their SHA-256 first. The preparation script does not download them. Supply the absolute path to your ClickHouse executable as the final argument. Raw exchange data is not redistributed here. Schemas, versions and settings are in `archive/real-day-baselines.json` (pyarrow 25.0.0, ClickHouse 25.8). Baseline output is written to scratch, not over the frozen evidence. Running Leroue itself needs a licensed SDK — request a pilot at licensing@leroue.com.

## How it was measured

- Intel Xeon 2.30 GHz cloud VM, gcc -O3, Node.js v22. Current phase measurements use median of three; historical native generated archive timings use best of five; Parquet/ClickHouse use a single full-day pass. See each JSON's metadata. MB/s means original JSON bytes per second, not compressed bytes.
- Memory is whole-process peak (Linux VmHWM), each step in its own process.
- Native C archive write timing starts from Live frames; restore ends with Live frames. Node phase timings include JSON-to-frame encoding and exact JSON replay. Disk, network and licence checks are excluded from these in-memory phase measurements, but included in the separate Parquet/ClickHouse workload.
- Field-read times are per-message codec reads, not network latency or strategy time.
- JSON and Parquet use 10,000-trade files like Leroue; ClickHouse uses one merged part per market including marks and indexes. ClickHouse and Parquet also restored every value exactly.
- This is an accelerated replay of a historical day, not a 24-hour live soak. kdb+ was not tested (no licensed runtime).
- Results are for this dataset and hardware; repeat on yours before you buy.

---

Suggested repository: `leroue-benchmarks` · Topics: leroue, market-data, financial-data, lossless, compression, timeseries, archive, parquet, clickhouse, c, python, nodejs

© 2026 Leroue · All Rights Reserved. This repository contains results and baseline scripts only — no Leroue codec, SDK, profiles or keys.
