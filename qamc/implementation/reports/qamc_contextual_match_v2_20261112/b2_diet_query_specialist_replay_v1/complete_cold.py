"""Resolve all mismatched development writer requests under the frozen Qwen service."""
from pathlib import Path
from runpy import run_path
import json
from wide_inventory import CORE, CROSS, RANK, READ, TRACKS
from qamc.transport_helpers import read_reference
from qamc.common import sha

HERE = Path(__file__).resolve().parent
RUN = CORE.ROOT / "cold_specialist_completion_v1"
PRIVATE = RUN / "private"
probe = RANK["PROBE"]
replay = run_path(str(HERE / "verify_cold.py"))
jobs = {(u, "COLD"): w for u, w in replay["missing_wires"].items()}
assert len(jobs) == 4 and set(replay["missing_wires"]) == replay["unmatched"]
archive = READ(CORE.ROOT / "figure17_memgate_wide_v1/private/FROZEN.json")
service = archive["service"]
assert read_reference()[1] == service
cards = {u: archive["cards"][u] for u, _ in jobs}
assert all(set(TRACKS) <= set(c["frames"]) for c in cards.values())
pin = {"service": service, "limits": {s: 4 for s in ("Writer", *TRACKS)},
       "jobs": {u: sha(w) for (u, _), w in jobs.items()},
       "frames": {u: sha(c["frames"]) for u,c in cards.items()}}
PRIVATE.mkdir(mode=0o700, parents=True, exist_ok=True)
with probe.runner_lock(RUN / "runner.lock"):
    probe.freeze(PRIVATE / "FROZEN.json", pin)
    path = PRIVATE / "SETTLED.json"
    if not path.exists():
        dispatcher = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))["Dispatch"]
        dispatcher.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
        dispatch = dispatcher(pin)
        # Deduplicate only the exact requests for these four previously exposed roots.
        replies = dispatch.stage("Writer", jobs, score=True)
        scores = {}
        for t in TRACKS:
            frames = {k: CORE.judge_wire_for(cards[k[0]]["frames"][t], r["answer"])
                      for k,r in replies.items() if r["status"] == "OK"}
            grades = dispatch.stage(t, frames, score=True)
            scores[t] = {u: CROSS["score"](r,cards[u]["positions"],t) for (u,_),r in grades.items()}
        probe.freeze(path, {"scores":scores, "writers":{u:r["status"] for (u,_),r in replies.items()},
                            "ledger": dispatch.ledger, "dispatch": dispatch.stats})
result = READ(path)
# Use the previous common roster even if a new response or grade is missing.
eligible = []
for uid, card in sorted(replay["cards"].items()):
    if uid in replay["rows"]:
        eligible.append(uid)
audit = []
for uid, row, extra in zip(eligible,replay["public_rows"],replay["extras"],strict=True):
    row["scores"].update(extra)
    if any(None in v for v in row["scores"].values()):
        continue
    values = row["scores"]["DIET_COUNT" if replay["uses_specialist"](replay["cards"][uid]["task"]) else "grounded"]
    if uid in replay["missing_wires"]:
        values = []
        for t in ("DetailedJudge","Figure14Judge"):
            grade = result["scores"][t].get(uid,{})
            parsed = (grade.get("match") or {}) if t=="DetailedJudge" else grade
            values.append(parsed.get("matched") if grade.get("status")=="OK" else None)
    audit.append((row, values))
assert len(audit)==145 and sum(row["positions"] for row,_ in audit)==787
def pair_pass(row, values, upper):
    return all((upper if n is None else n == row["positions"]) for n in values)
pairs = [(a,b) for a in audit if a[0]["stratum"]=="all_A" for b in audit if b[0]["stratum"]!="all_A"
         and a[0]["family"]==b[0]["family"] and a[0]["input_group"]!=b[0]["input_group"]]
summary = {"tasks":len(audit), "positions":787, "dispatch":result["dispatch"], "pairs":len(pairs),
           "position_bounds": [[sum((upper*r["positions"] if v[i] is None else v[i]) for r,v in audit)
                                for upper in (0,1)] for i in (0,1)],
           "pair_bounds":[sum(pair_pass(*a,upper) and pair_pass(*b,upper) for a,b in pairs)
                          for upper in (False,True)]}
print(json.dumps(summary,indent=2))
