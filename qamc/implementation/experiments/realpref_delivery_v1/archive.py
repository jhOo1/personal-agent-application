"""Make a replayable RealPref aggregate package without copying source records."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
import json
from pathlib import Path

from settle import settle


def load(path):
    return json.loads(path.read_bytes())


def write(out, name, value):
    (out / name).write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


def costs(root):
    groups = defaultdict(Counter)
    for folder in (root / "transport").glob("*/visible/*"):
        record = load(folder / "record.json")
        method = record["unit"]["method"].split("/")[0]
        stage = record["unit"]["stage"]
        segment = "synthetic" if "Synthetic" in stage else "scoring" if "Scoring" in stage else "generation"
        counts = groups[f"{segment}/{method}"]
        counts["physical"] += 1
        counts[f"status_{record['status']}"] += 1
        usage = record.get("usage") or {}
        counts["reported_tokens"] += usage.get("total_tokens", 0)
        counts["usage_unknown"] += int(not usage)
    return dict(groups)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("run", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    source = load(args.run / "SETTLED.json")
    anonymous = {**source, "rows": sorted(source["rows"], key=lambda row: json.dumps(row, sort_keys=True))}
    verify = settle(anonymous)
    if verify != settle(source):
        raise ValueError("Removing source order changed results")
    write(args.out, "ANONYMOUS.json", anonymous)
    write(args.out, "RESULT.json", verify)
    accounting = costs(args.run)
    if sum(v["physical"] for v in accounting.values()) != source["ledger"]["physical"]:
        raise ValueError("The transport ledger does not reconcile")
    write(args.out, "COMPUTE.json", accounting)
    if (args.run / "QUALITY_RESULT.json").is_file():
        write(args.out, "QUALITY_RESULT.json", load(args.run / "QUALITY_RESULT.json"))
