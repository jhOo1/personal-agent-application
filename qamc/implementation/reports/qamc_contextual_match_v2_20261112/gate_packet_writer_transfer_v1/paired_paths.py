"""Compare archived selector and writer substitutions around the identical Gate draw."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

here = Path(__file__).resolve().parent
run = here.parents[2] / "runs" / here.parent.name
read = lambda path: json.loads(path.read_bytes())
cards = read(run / here.name / "private/FROZEN.json")["cards"]
letters = read(run / here.name / "private/SETTLED.json")["rows"]
roster = read(run / "common_writer_composition_v1/private/FROZEN.json")["cards"]
archive = {(r["uid"], r["method"]): r for r in read(here.parent / "paper_baseline_validation_156_v1/RESULT_ROWS.json")}
profiles = {g: i for i, g in enumerate(sorted({roster[u]["group"] for u in cards}))}
cells = Counter()
out = []
for letter in letters:
    uid = letter["uid"]
    gate = archive[uid, "GEPA_SELECTED_BOUNDS"]
    alternate = archive[uid, "GOAL_EFFECT_GEPA"]
    assert roster[uid]["partition"] == "development"
    assert gate["actor_request_sha256"] == cards[uid]["gate_wire"]
    assert sha256(gate["answer"].encode()).hexdigest() == roster[uid]["reference_sha256"]["STRONG_GATE"]
    assert cards[uid]["request"]["messages"][1] == gate["actor_request"]["messages"][1]
    if alternate["actor_status"] != "OK":
        continue
    flags = []
    scores = []
    for row in (gate, alternate, letter):
        s = row["score"]
        assert len(row["judge_statuses"]) == 6 and set(row["judge_statuses"].values()) == {"OK"}
        assert row["actor_status"] == "OK" and s["task_completeness"] in range(6)
        vals = [s[k] for k in ("aar_numerator", "aar_denominator", "mr_numerator", "mr_denominator", "task_completeness")]
        scores.append(vals)
        flags.append(int(vals[0] == vals[1] and vals[2] == 0 and vals[4] == 5))
    assert len({(s[1], s[3]) for s in scores}) == 1
    pattern = "".join(map(str, flags))
    cells[pattern] += 1
    out.append({"profile": profiles[roster[uid]["group"]], "scores": scores, "joint": pattern})
assert len(cards) == len(letters) == 31 and len({r["uid"] for r in letters}) == 31 and len(out) == 30
print(json.dumps({"assigned": 31, "complete": 30, "arms": ["gate", "alternate_selector", "alternate_writer"],
                  "counts": cells, "rows": sorted(out, key=lambda r: (r["joint"], r["scores"]))}, indent=2))
