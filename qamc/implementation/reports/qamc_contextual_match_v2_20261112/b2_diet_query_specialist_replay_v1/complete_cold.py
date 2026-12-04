"""Resolve all mismatched development writer requests under the frozen Qwen service."""
from pathlib import Path
from runpy import run_path
import json
import sys
from wide_inventory import CORE, CROSS, RANK, READ, TRACKS
from qamc.transport_helpers import read_reference
from qamc.common import sha

HERE = Path(__file__).resolve().parent
bypass = sys.argv[1:] == ["--bypass"]
if sys.argv[1:] and not bypass:
    raise ValueError("Unknown replay selection")
RUN = CORE.ROOT / ("cold_specialist_bypass_v1" if bypass else "cold_specialist_completion_v1")
PRIVATE = RUN / "private"
probe = RANK["PROBE"]
replay = run_path(str(HERE / "verify_cold.py"),init_globals={"BYPASS_ONLY":bypass})
jobs = {(u, "COLD"): w for u, w in replay["missing_wires"].items()}
assert len(jobs) == (1 if bypass else 4) and set(replay["missing_wires"]) == replay["unmatched"]
archive = READ(CORE.ROOT / "figure17_memgate_wide_v1/private/FROZEN.json")
service = archive["service"]
assert read_reference()[1] == service
cards = {u: archive["cards"][u] for u, _ in jobs}
assert all(set(TRACKS) <= set(c["frames"]) for c in cards.values())
pin = {"service": service, "limits": {s: len(jobs) for s in ("Writer", *TRACKS)},
       "jobs": {u: sha(w) for (u, _), w in jobs.items()},
       "frames": {u: sha(c["frames"]) for u,c in cards.items()}}
PRIVATE.mkdir(mode=0o700, parents=True, exist_ok=True)
if not (PRIVATE / "SETTLED.json").is_file():
    raise SystemExit("The archived cold trial used a legacy grader. Restore its ledger before read-only replay.")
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
routed_result = READ(CORE.ROOT / "cold_specialist_completion_v1/private/SETTLED.json")
# Use the previous common roster even if a new response or grade is missing.
eligible = []
for uid, card in sorted(replay["cards"].items()):
    if uid in replay["rows"]:
        eligible.append(uid)
audit = []
bypass_rows = []
for uid, row, extra in zip(eligible,replay["public_rows"],replay["extras"],strict=True):
    row["scores"].update(extra)
    if any(None in v for v in row["scores"].values()):
        continue
    values = row["scores"]["DIET_COUNT" if replay["uses_specialist"](replay["cards"][uid]["task"]) else "grounded"]
    if bypass:
        values = row["scores"]["DIET_COUNT"]
    source = result if uid in result["writers"] else routed_result
    if uid in source["writers"]:
        values = []
        for t in ("DetailedJudge","Figure14Judge"):
            grade = source["scores"][t].get(uid,{})
            parsed = (grade.get("match") or {}) if t=="DetailedJudge" else grade
            values.append(parsed.get("matched") if grade.get("status")=="OK" else None)
    audit.append((row, values))
    if bypass and not replay["uses_specialist"](replay["cards"][uid]["task"]):
        bypass_rows.append((row["scores"]["grounded"],values))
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
if bypass:
    # Hindsight diagnostic: one endpoint per distinct query family, equal weight per position
    # and scoring track. On a summed-score tie, retain the fixed specialist.
    families = {}
    directions = {}
    individual_gain = [0,0]
    for row, fixed in audit:
        family = families.setdefault(row["family"], [0,0])
        delta = [row["scores"]["grounded"][i] - fixed[i] for i in (0,1)]
        direction = sum(delta)
        directions.setdefault(row["family"],set()).add((direction>0)-(direction<0))
        for i in (0,1):
            family[i] += delta[i]
            if direction>0:
                individual_gain[i] += delta[i]
    winners = [delta for delta in families.values() if sum(delta)>0]
    summary["hindsight_query_family"] = {
        "families":len(families),"prefer_grounded":len(winners),
        "families_with_opposite_task_winners":sum({-1,1}<=signs for signs in directions.values()),
        "per_task_hindsight_gain":individual_gain,
        "position_gain_over_fixed":[sum(delta[i] for delta in winners) for i in (0,1)]}
    summary["common_bypassed"] = len(bypass_rows)
    summary["router_vs_fixed"] = [
        {"wins":sum(a[i]>b[i] for a,b in bypass_rows),"ties":sum(a[i]==b[i] for a,b in bypass_rows),
         "losses":sum(a[i]<b[i] for a,b in bypass_rows)} for i in (0,1)]
print(json.dumps(summary,indent=2))
