"""Public-data adapter, not a codec. Keep every Binance historical trade column.
Usage: python3 tools/leroue/prepare-real-data.py /tmp/leroue-real
Input ZIPs: SYMBOL.zip from data.binance.vision, 2024-01-01 daily spot trades.
No invented event times; this is CSV-derived JSON, not a captured WebSocket feed.
"""
import csv
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile

root = Path(sys.argv[1])
manifest = []
for symbol in ["BTCUSDT", "LTCUSDT", "LINKUSDT"]:
    source = root / (symbol + ".zip")
    with zipfile.ZipFile(source) as z:
        entry = z.infolist()[0]
        n = 0
        first = None
        last = None
        source_hash = hashlib.sha256()
        with z.open(entry) as f, (root / (symbol + ".jsonl")).open("w") as out, (root / (symbol + ".csv")).open("wb") as original:
            for row_bytes in f:
                source_hash.update(row_bytes)
                original.write(row_bytes)
                row = next(csv.reader([row_bytes.decode().strip()]))
                if len(row) != 7:
                    raise ValueError("unexpected historical row")
                t, p, q, quote, timestamp, maker, best = row
                obj = {"t": int(t), "p": p, "q": q, "quoteQty": quote, "T": int(timestamp), "m": maker == "True", "M": best == "True"}
                # Verify all seven source values survive the adapter, including decimal spelling.
                back = [str(obj["t"]), obj["p"], obj["q"], obj["quoteQty"], str(obj["T"]), str(obj["m"]), str(obj["M"])]
                if back != row:
                    raise ValueError("adapter changed a source value")
                out.write(json.dumps(obj, separators=(",", ":")) + "\n")
                first = obj["T"] if first is None else first
                last = obj["T"]
                n += 1
        manifest.append({"symbol": symbol, "date": "2024-01-01", "sourceUrl": f"https://data.binance.vision/data/spot/daily/trades/{symbol}/{symbol}-trades-2024-01-01.zip", "zipSha256": hashlib.sha256(source.read_bytes()).hexdigest(), "csvSha256": source_hash.hexdigest(), "csvBytes": entry.file_size, "messages": n, "firstTimestampMs": first, "lastTimestampMs": last, "jsonSha256": hashlib.file_digest((root / (symbol + ".jsonl")).open("rb"), "sha256").hexdigest()})
        print(symbol, n)
(root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")