"""Rejoin archived fixed-writer endpoints to the final development entry."""
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from runpy import run_path
import sys

entry = Path(__file__).resolve().parent
research = Path(sys.argv[1]).resolve()
sys.argv = [str(entry / "verify.py"), str(research)]
sys.path.insert(0, str(entry))
with redirect_stdout(StringIO()):
    verified = run_path(str(entry / "verify.py"))
rescue = verified["rescue"]
p = rescue["p"]
trials = verified["alignment"]["narrow"]
read, sha = p["read"], p["sha"]

narrow_hash = {}
for folder in ("dominant_packet_contrast_v1", "dominant_packet_remainder_v1"):
    for row in read(p["ROOT"] / folder / "private/Writer_MANIFEST.json")["units"]:
        unit = row["unit"]
        if unit["method"] == "NARROW":
            narrow_hash[unit["root_id"]] = sha(row["request"])
restore_hash = {u: rescue["terminal"][u][1] for u in rescue["choices"]}
routes = Counter()
wide = Counter()
other_paths = Counter()
grade_matches = {"narrow_requests": Counter(), "restored_requests": Counter()}
for uid, digest in narrow_hash.items():
    actual = verified["terminal"][uid][1]
    wave = trials["fresh"][uid]
    if actual == digest:
        route = "narrow_requests"
        grades = wave["keep"], wave["narrow"]
    elif actual == restore_hash.get(uid):
        route = "restored_requests"
        grades = rescue["rows"][uid]["narrow"], rescue["rows"][uid]["restore"]
    else:
        route = "other_requests"
        other_paths["language_practice" if uid in verified["practice"] else "other"] += 1
    routes[route] += 1
    for i, track in enumerate(("detailed", "figure14")):
        wide[track + "_broad"] += wave["keep"][i]
        wide[track + "_narrow"] += wave["narrow"][i]
        if route == "other_requests":
            continue
        x, y = (row[i] for row in grades)
        if x is not None and y is not None:
            counts = grade_matches[route]
            counts[track + "_positions"] += wave["positions"]
            counts[track + "_before"] += x
            counts[track + "_after"] += y
assert len(narrow_hash) == len(trials["fresh"]) == 32
print(json.dumps(dict(verified_assignments=len(verified["terminal"]), routes=routes,
                      archived_contrast=wide, exact_wire_strata=grade_matches,
                      other_paths=other_paths), indent=2, sort_keys=True))
