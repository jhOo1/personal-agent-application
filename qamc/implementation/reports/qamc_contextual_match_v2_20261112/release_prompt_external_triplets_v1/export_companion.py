"""Offline export of anonymous paired scores from the frozen development receipts."""
import json
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path

from qamc.common import parse_object, sha

here = Path(__file__).resolve().parent
with redirect_stdout(StringIO()):
    source = run_path(str(here / "match.py"))

arms = ("qamc", "rp", "memadapter")
metrics = ("OPB", "UPB", "RII", "FM", "VG", "Judge")
read = source["league"]["read"]
study = source["root"] / here.name
pin = source["pin"]
expected = {(u, a): h for u, a, h in pin["jobs"]}
seen = {}
for path in study.glob("Short/visible/*/record.json"):
    receipt = read(path)
    key = receipt["unit"]["root_id"], receipt["unit"]["method"]
    assert key not in seen and receipt["status"] == "OK"
    assert receipt["reference_config_sha256"] == pin["service"]
    assert receipt["request_sha256"] == expected[key] == sha(read(path.with_name("request.json")))
    grade = parse_object(read(path.with_name("response.json"))["answer"])
    seen[key] = {m: grade[m] for m in metrics}
    assert all(type(x) is int and 0 <= x <= 5 for x in seen[key].values())
    assert "match" not in grade and "full_match" not in grade
assert set(seen) == set(expected)
rows = []
for uid, r in zip(source["cases"], source["rows"], strict=True):
    match = {a: r["control"] if a == "qamc" else source["league"]["paired_rows"][uid][a] for a in arms}
    rows.append(dict(positions=r["positions"], match=match, short={a: seen[uid, a] for a in arms}))
rows.sort(key=lambda row: json.dumps(row, sort_keys=True))
synthetic = [{a: seen[f"synthetic-{i}", a] for a in ("compliant", "contradictory")} for i in range(2)]
print(json.dumps(dict(rows=rows, synthetic=synthetic), indent=2))
