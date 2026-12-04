"""Count recoverable B-only task totals under both adapted grading tracks."""
from pathlib import Path
import json

rows = [r for r in json.loads(Path(__file__).with_name("QWEN_WRITER_CORRECTION.json").read_bytes())["rows"]
        if r["stratum"] == "B_only"]
assert len(rows) == 24
methods = ("old", "empty", "rp")
assert all(len(r["scores"][m]) == 2 and None not in r["scores"][m] for r in rows for m in methods)
print("tasks / source groups / positions", len(rows), len({r["group"] for r in rows}), sum(r["positions"] for r in rows))
for method in methods:
    print(method, [sum(r["scores"][method][i] for r in rows) for i in range(2)])
print("RP strictly above anchor on both tracks")
for r in rows:
    scores = r["scores"]
    if all(scores["rp"][i] > scores["old"][i] for i in range(2)):
        print(r["group"], r["task"], r["task_history"], *(scores[m] for m in methods))
print("Equal anchor/empty totals on both tracks", sum(r["scores"]["old"] == r["scores"]["empty"] for r in rows))
