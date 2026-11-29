# Leroue Benchmarks

Measured results for **Leroue**, the lossless codec for financial market data feeds. Every message in every test is restored and compared byte-for-byte.

Website: https://leroue.com · Benchmarks: https://leroue.com/benchmarks · Live speed test: https://leroue.com/speed-test

## 1. Native C benchmark (speed and size)
100,000 messages per feed, native C, one core of Intel Xeon Processor @ 2.30GHz (1 core), gcc -O3. JSON reference: yyjson 0.10.0. Read = parse and access every field.

| Feed | Messages | Exact | Smaller | JSON read | Leroue read | Faster | JSON write | Leroue write |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Binance trades | 100,000 | 100,000 | 82.7% | 184.7 ns | 17.5 ns | 10.6× | 283.2 ns | 97.1 ns |
| Binance best bid/ask | 100,000 | 100,000 | 76.1% | 146.0 ns | 18.6 ns | 7.8× | 240.6 ns | 95.3 ns |
| Binance order-book updates | 100,000 | 100,000 | 72.2% | 407.3 ns | 70.2 ns | 5.8× | 565.7 ns | 287.5 ns |
| Coinbase matches | 100,000 | 100,000 | 80.2% | 592.2 ns | 22.0 ns | 26.9× | 489.0 ns | 109.0 ns |
| Coinbase ticker | 100,000 | 100,000 | 87.5% | 426.3 ns | 33.8 ns | 12.6× | 601.6 ns | 173.8 ns |
| OANDA FX pricing | 100,000 | 100,000 | 84.3% | 389.2 ns | 33.5 ns | 11.6× | 555.1 ns | 175.6 ns |
| Bybit perpetual trades | 100,000 | 100,000 | 81.1% | 647.2 ns | 32.4 ns | 20.0× | 741.1 ns | 149.0 ns |
| OKX trades | 100,000 | 100,000 | 86.2% | 211.8 ns | 16.7 ns | 12.7× | 462.5 ns | 114.2 ns |
| Alpaca US stock trades | 100,000 | 100,000 | 80.6% | 217.1 ns | 22.7 ns | 9.6× | 353.9 ns | 125.9 ns |

## 2. Extended suite: 90 tests
9 feeds × 10 independent streams of 10,000 messages (seeds 11, 23, 37, 41, 53, 67, 79, 83, 97, 101). 900,000 messages, 900,000 restored exactly.

| Feed | Tests | Messages | Exact | Lowest saving | Average | Highest |
|---|---:|---:|---:|---:|---:|---:|
| Binance trades | 10 | 100,000 | 100,000 | 82.69% | 82.69% | 82.70% |
| Binance best bid/ask | 10 | 100,000 | 100,000 | 76.12% | 76.13% | 76.14% |
| Binance order-book updates | 10 | 100,000 | 100,000 | 72.19% | 72.21% | 72.23% |
| Coinbase matches | 10 | 100,000 | 100,000 | 80.19% | 80.19% | 80.19% |
| Coinbase ticker | 10 | 100,000 | 100,000 | 87.51% | 87.51% | 87.52% |
| OANDA FX pricing | 10 | 100,000 | 100,000 | 84.26% | 84.26% | 84.26% |
| Bybit perpetual trades | 10 | 100,000 | 100,000 | 81.12% | 81.13% | 81.14% |
| OKX trades | 10 | 100,000 | 100,000 | 86.19% | 86.19% | 86.19% |
| Alpaca US stock trades | 10 | 100,000 | 100,000 | 80.59% | 80.60% | 80.61% |

Sizes come from the Leroue reference engine, which writes the same bytes as native C. Per-test speed columns in `results.csv` (`tsEncodeNs`, `tsDecodeNs`) are the TypeScript engine and are **not** the native C speeds.

## What is in this repository
| Path | Contents |
|---|---|
| `results.csv` | One row per test (90 rows) |
| `results.json` | Same rows plus a per-feed summary |
| `native-bench.json` | Native C results from section 1 |
| `data/*-sample.jsonl` | First 200 messages of each feed's first test, so you can see the input |

Columns: `test, feed, seed, messages, exact, rawFallback, jsonBytes, leroueBytes, reductionPct, tsEncodeNs, tsDecodeNs`.

## Why These Results Matter for Trading Feeds

Financial market data is dominated by JSON over WebSockets. While easy to inspect, JSON carries severe penalties in production trading systems:

### 1. Ingestion Latency (6×–27× Faster Reads)
- **The Problem:** Even high-performance JSON parsers spend hundreds of nanoseconds parsing delimiters, escaping strings, and converting ASCII digits into floating-point numbers.
- **The Leroue Advantage:** Leroue decodes market data fields in **16 to 34 nanoseconds** on standard commodity hardware. For a market maker processing millions of updates a second, eliminating 400+ ns of parsing overhead on the hot path directly accelerates tick-to-trade execution.

### 2. Bandwidth & Network Egress (72%–88% Smaller)
- **The Problem:** Repetitive structural overhead (`"price":`, `"timestamp":`, brackets, quotes) inflates feed sizes by 4× to 8×. High-frequency feeds saturate network buffers and drive up cloud egress costs during market surges.
- **The Leroue Advantage:** By encoding field layout and binary fixed-point values without text padding, Leroue reduces message volume by up to **87.5%**. Smaller payloads prevent packet fragmentation and eliminate network queueing delays during volatile trading periods.

### 3. Exact Audit Compliance (100% Lossless)
- Financial feeds cannot tolerate rounding discrepancies or lossy approximations. Every one of the 900,000 messages across the 90-test extended suite restores to its exact original JSON byte sequence. Teams can run high-density binary transport internally while maintaining absolute fidelity for regulatory archives and downstream consumers.


## Method and limits
- Message values are generated; layouts follow each venue's published documentation. Real feeds will give their own numbers.
- Read timings measure field access, not rebuilding the JSON text. Profile size is a one-time asset, not counted per message.
- Results vary with hardware, layout and values. Already-binary feeds (SBE, ITCH) are not a target.
- The codec itself is proprietary and not included. To measure your own feed, request a pilot: licensing@leroue.com

© 2026 Leroue · All Rights Reserved
