"""Summarize the settled paired trial without publishing source text or receipts."""
import json
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
root = Path(sys.argv[1]) / "runs" / here.parent.name
folder = root / here.name / "private"
def read(file):
    return json.loads(file.read_bytes())
data = read(folder / "practice_jobs.json")
results = read(folder / "practice_results.json")
prior = read(root / "empty_writer_residuals_v1/private/practice_results.json")
assert len(results["rows"]) == len(prior["rows"]) == len(data["queries"])
buckets = {}
for (uid, query), row, old in zip(data["queries"].items(), results["rows"], prior["rows"], strict=True):
    assert data["positions"][uid] == row["positions"] == old["positions"]
    group = next(lang for lang in ("韩语", "法语", "俄语") if lang in query)
    for name in ("all", group):
        part = buckets.setdefault(name, dict(assigned=0, complete=0, positions=0,
                                             archived=[0,0], control=[0,0], rehearsal=[0,0],
                                             delta_bounds=[[0,0],[0,0]]))
        part["assigned"] += 1
        values = (old["PRACTICE"], row["PRIOR"], row["PRACTICE"])
        for j in (0,1):
            control, rehearsal = row["PRIOR"][j], row["PRACTICE"][j]
            limit = row["positions"]
            part["delta_bounds"][j][0] += (rehearsal or 0) - (limit if control is None else control)
            part["delta_bounds"][j][1] += (limit if rehearsal is None else rehearsal) - (control or 0)
        if any(None in v for v in values):
            continue
        part["complete"] += 1
        part["positions"] += row["positions"]
        for k, v in zip(("archived","control","rehearsal"), values, strict=True):
            for j in (0,1):
                part[k][j] += v[j]
print(json.dumps(dict(groups=buckets, statuses=results["statuses"], tokens=results["tokens"]),
                 ensure_ascii=False, indent=2))
