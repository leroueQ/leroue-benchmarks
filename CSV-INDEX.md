# All Leroue spreadsheet results

Every measurement JSON is preserved and has a matching `<name>-all-fields.csv`. These have two columns: `json_path` (dot/bracket field path) and `value_json` (JSON-encoded scalar). They retain **every scalar**, including summary, provenance, configuration arrays, original timing, range queries, Parquet baseline replay and metadata. Numbers/booleans/null retain their JSON type rather than being silently turned into strings. Empty arrays are represented explicitly. JSON is authoritative.

## Live

| CSV | Rows | Contents |
|---|---:|---|
| `live/native-bench.csv` | 9 | Native C generated layouts, bytes, encode/read timing, JSON endpoints, mismatches |
| `live/real-native-speed.csv` | 3 | Native speed on real historical markets, all seven fields; full JSON output separately |
| `live/synthetic-90-results.csv` | 90 | Original generated stream sizes, exact counts, raw fallback and **TypeScript** timing |

## Archive

| CSV | Rows | Contents |
|---|---:|---|
| `archive/current-real-day-totals.csv` | 3 | Current solid whole-day net bytes (profile once), saved bytes, improvements/regressions |
| `archive/current-real-day-markets.csv` | 9 | Current market × level, original/current sizes, excludes shared profile |
| `archive/current-competitors.csv` | 4 | Current Fast/Dense storage versus frozen tuned comparator totals |
| `archive/column-delta-real.csv` | 387 | 129 batches × three levels, hashes, exactness, current/original bytes; indexedFastBytes repeated per batch |
| `archive/column-delta-synthetic.csv` | 270 | 90 generated streams × three levels, all upgrade gains and ties |
| `archive/column-delta-results.csv` | 657 | Original combined export, preserved unchanged |
| `archive/column-delta-phases.csv` | 384 | All C/Node archive/JSON phases, wall/CPU, throughput, process peak RSS, exactness |
| `archive/synthetic-90-results.csv` | 90 | Original generated archive size tests, comparator sizes and reductions |
| `archive/native-archive-speed.csv` | 9 | **Frozen pre-upgrade** native archive and JSON+zstd write/restore speed |
| `archive/synthetic-presets-indexed.csv` | 54 | Original presets/indexed study, full nested fields as dot/bracket columns |
| `archive/real-day-baselines.csv` | 3 | Full-day Parquet/ClickHouse bytes, wall/CPU, replay, hashes, available process peak |

## Real flow

| CSV | Rows | Contents |
|---|---:|---|
| `flow/real-day-batches.csv` | 516 | Original 129 rolling files × four configs; includes replay/encode/range fields |
| `flow/real-day-summary.csv` | 3 | **Original pre-upgrade** market summaries; nested arrays flattened |
| `flow/original-real-day-totals.csv` | 1 | Original pre-upgrade full-day aggregates, not current archive headlines |
| `flow/sources.csv` | 3 | URLs, source hashes, trade counts, timestamp spans |

## Do not double-count

CSV config tables repeat parent batch fields. Sum archive config bytes **after filtering one level/indexed setting**. Count original live/JSON bytes and indexedFastBytes once per batch, not once per config row. Current net totals add the shared profile once, while individual archive/market rows exclude it. Repeated summaries describe the same corpus; do not count them as extra unique messages.

Open the files directly in a spreadsheet, import comma-separated UTF-8, and set hashes/long ids as text. Blank absent cells mean unavailable; `null` means a recorded JSON null, not zero. Dot/bracket column names are source field paths, not undocumented units: see METHODOLOGY.md and the source metadata. Most percentages use `100 × (1 − stored/reference)`; a negative saving means larger.

Regenerate all measurement exports with `python3 inspect-benchmarks.py --export` (Python 3.11+, no packages). Verify the untouched release with `--verify`; use `--report` to rebuild the complete markdown report. Future contributions should live in a separate study folder with their own provenance and checksums.