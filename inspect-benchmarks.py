"""Public, standard-library-only result inspector/exporter; contains no codec.
Python 3.11+: python3 inspect-benchmarks.py --verify / --export / --report
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load(name):
    return json.loads((ROOT / name).read_text())


def flatten(value, prefix=""):
    result = {}
    if isinstance(value, dict):
        for key, item in value.items():
            result.update(flatten(item, f"{prefix}.{key}" if prefix else key))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            result.update(flatten(item, f"{prefix}[{index}]"))
        if not value:
            result[prefix] = "[]"
    else:
        result[prefix] = value
    return result


def write_csv(path, rows):
    rows = list(rows)
    keys = list(dict.fromkeys(key for row in rows for key in row))
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=keys)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: "null" if v is None else str(v).lower() if isinstance(v, bool) else v for k, v in row.items()})


def export():
    # Long-form exports retain every scalar, including metadata and summary fields.
    # JSON-encoded values distinguish strings, numbers, booleans and null exactly.
    for path in sorted(p for folder in ["live", "archive", "flow"] for p in (ROOT / folder).glob("*.json")):
        data = json.loads(path.read_text())
        write_csv(path.with_name(path.stem + "-all-fields.csv"),
                  ({"json_path": key, "value_json": json.dumps(value, ensure_ascii=False)}
                   for key, value in flatten(data).items()))
    direct = {
        "live/native-bench.csv": ("live/native-bench.json", "profiles"),
        "live/real-native-speed.csv": ("flow/real-native-results.json", None),
        "archive/native-archive-speed.csv": ("archive/synthetic-90-tests.json", "native.feeds"),
        "archive/synthetic-presets-indexed.csv": ("archive/synthetic-presets-indexed.json", "rows"),
        "archive/real-day-baselines.csv": ("archive/real-day-baselines.json", "rows"),
        "archive/column-delta-phases.csv": ("archive/column-delta-phases.json", "rows"),
        "flow/sources.csv": ("flow/sources.json", None),
        "flow/real-day-summary.csv": ("flow/summary.json", "summary"),
    }
    for dest, (source, key) in direct.items():
        data = load(source)
        if key:
            for segment in key.split("."):
                data = data[segment]
        write_csv(ROOT / dest, (flatten(row) for row in data))
    for source, dest in [
        ("flow/real-day-results.json", "flow/real-day-batches.csv"),
        ("archive/column-delta-real.json", "archive/column-delta-real.csv"),
        ("archive/column-delta-synthetic.json", "archive/column-delta-synthetic.csv"),
    ]:
        rows = []
        for row in load(source)["rows"]:
            parent = flatten({k: v for k, v in row.items() if k != "configs"})
            for config in row["configs"]:
                rows.append({**parent, **flatten(config)})
        write_csv(ROOT / dest, rows)
    summary = load("archive/column-delta-summary.json")["real"]
    write_csv(ROOT / "archive/current-real-day-totals.csv", summary["totals"])
    write_csv(ROOT / "archive/current-real-day-markets.csv",
              ({"symbol": r["symbol"], "jsonZstd19Bytes": r["jsonZstd19Bytes"], **config}
               for r in summary["markets"] for config in r["totals"]))
    write_csv(ROOT / "archive/current-competitors.csv", summary["competitors"])
    write_csv(ROOT / "flow/original-real-day-totals.csv", [flatten(load("flow/summary.json")["total"])])
    print("Exported all JSON fields and spreadsheet-ready measurement tables.")


def table(headers, rows):
    return "| " + " | ".join(headers) + " |\n| " + " | ".join(["---"] * len(headers)) + " |\n" + "".join(
        "| " + " | ".join(map(str, row)) + " |\n" for row in rows)


def report():
    real = load("archive/column-delta-summary.json")["real"]
    text = "# Leroue — complete measured results\n\nGenerated only from frozen public JSON; no new timing runs.\n\n"
    text += "## Real historical trade data: native Live reads\n\nAll seven fields; ns/message, not network latency. Values-to-frame excludes JSON parsing; frame-to-JSON is a separate measured endpoint.\n\n"
    text += table(["Market", "Messages", "yyjson read ns", "Live read ns", "Read speedup", "Values → frame ns", "Frame → JSON ns"],
                  ([r["symbol"], r["messages"], r["jsonReadNs"], r["leroueReadNs"], f'{r["jsonReadNs"]/r["leroueReadNs"]:.2f}×', r["valuesToFrameNs"], r["frameToJsonNs"]] for r in load("flow/real-native-results.json")))
    text += "\n## Current full-day net archive storage\n\n1,278,589 trades / 129 rolling files; includes the 292-byte profile once, not per file. MB = 1,000,000 bytes.\n\n"
    text += table(["Level", "Current net bytes", "Net MB", "vs JSON+zstd19 smaller %", "Improved files", "Regressions"],
                  ([r["level"], r["netBytes"], f'{r["netBytes"]/1e6:.6f}', r["vsJsonZstd19Pct"], r["improvedFiles"], r["regressions"]] for r in real["totals"]))
    text += f'\nIndexed Fast net storage: **{real["indexedFastNetBytes"]:,} bytes**. Indexed trades seekability for size; it is not always smaller than the competitors.\n\n'
    text += table(["Frozen comparator", "Stored bytes", "Dense smaller %", "Fast smaller %"],
                  ([r["name"], r["bytes"], r["denseSmallerPct"], r["fastSmallerPct"]] for r in real["competitors"]))
    text += "\n## Current real-day market storage (profile excluded in per-market rows)\n\n"
    text += table(["Market", "Level", "Legacy bytes", "Current bytes", "Saved bytes"],
                  ([r["symbol"], c["level"], c["legacyBytes"], c["newBytes"], c["savedBytes"]] for r in real["markets"] for c in r["totals"]))
    text += "\n## Generated native Live reference (nine formats)\n\nGenerated fixtures, not recordings from all nine venues. JSON and Leroue endpoints are given separately; timings use the source metadata.\n\n"
    text += table(["Feed", "Messages", "JSON bytes", "Live bytes", "JSON read ns", "Live encode ns", "Live decode ns"],
                  ([r[k] for k in ["id", "msgs", "jsonBytes", "leroueBytes", "jsonReadNs", "leroueEncodeNs", "leroueDecodeNs"]] for r in load("live/native-bench.json")["profiles"]))
    text += "\n## Current and original native/Node phase measurements — every row\n\n" + load("archive/column-delta-phases.json")["metadata"]["timing"] + "\n\n" + load("archive/column-delta-phases.json")["metadata"]["memory"] + "\n\n`old` = original archive, `new` = complete current winner. Node includes exact JSON conversion; C archive returns frames. Never compare these as equal endpoints. Generated feeds use one seed-11 fixture; real markets use their first 10,000 trades. Process peak is not isolated codec memory.\n\n"
    fields = ["feed", "engine", "kind", "level", "phase", "storedBytes", "wallMs", "cpuMs", "originalJsonMBs", "processPeakRssKiB", "exact"]
    text += table(fields, ([r.get(k, "") for k in fields] for r in load("archive/column-delta-phases.json")["rows"]))
    text += "\n## Historical generated archive speed (frozen pre-upgrade)\n\nBest of five native runs; not current-upgrade speeds. Restore returns Live frames, while JSON+zstd restore returns JSON.\n\n"
    fields = ["feed", "jsonBytes", "archiveBytes", "jsonZstd19Bytes", "archiveMBs", "restoreMBs", "jsonZstd19MBs", "jsonUnzstdMBs"]
    text += table(fields, ([r[k] for k in fields] for r in load("archive/synthetic-90-tests.json")["native"]["feeds"]))
    text += "\n## Generated archive upgrade: all 90 streams, three levels\n\n"
    synthetic = load("archive/column-delta-summary.json")["synthetic"]
    text += table(["Level", "Original bytes", "Current bytes", "Saved bytes", "Improved / 90", "Regressions"],
                  ([r[k] for k in ["level", "legacyBytes", "newBytes", "savedBytes", "improvedFiles", "regressions"]] for r in synthetic["totals"]))
    text += "\nMost generated stock profiles see no additional column-delta gain; ties and losses are retained in the downloadable tables. The complete winner rule protects size against the original archive at the same compressor/level, not against every other system.\n\n"
    text += "## Full record access\n\nOpen CSV-INDEX.md for all spreadsheet exports, including every preset/indexed row, every original real-day batch, current per-batch results, baselines and source hashes. Every scalar JSON field also has an `-all-fields.csv` export. Frozen original results are retained, including larger files and slower measurements. No results have been discarded.\n"
    (ROOT / "BENCHMARK-RESULTS.md").write_text(text)
    print(text[:4000])


def verify():
    entries = (ROOT / "SHA256SUMS.txt").read_text().splitlines()
    for entry in entries:
        digest, name = entry.split("  ", 1)
        path = (ROOT / name).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file():
            raise ValueError(f"Invalid or missing checksum path: {name}")
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Checksum mismatch: {name}")
    listed = {e.split("  ", 1)[1] for e in entries}
    actual = {p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.name != "SHA256SUMS.txt"}
    if actual != listed:
        raise ValueError(f"Unlisted/missing files: {actual ^ listed}")
    print(f"Verified {len(entries)} files; no unlisted files.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--export", action="store_true")
    parser.add_argument("--report", action="store_true")
    args = parser.parse_args()
    if args.verify:
        verify()
    if args.export:
        export()
    if args.report or not any(vars(args).values()):
        report()