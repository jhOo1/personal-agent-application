"""Offline sharp task-level bounds using only the frozen development roster."""
import json
import re
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path

here = Path(__file__).resolve().parent
with redirect_stdout(StringIO()):
    rollup = run_path(str(here.parent / "empty_writer_residuals_v1/rollup.py"))
panel = rollup["panel"]
narrow = panel["narrow"]
rescue = panel["rescue"]
practice = {u: r["PRACTICE"] for u, r in zip(rollup["prepared"]["queries"], rollup["grades"], strict=True)}
result = {}
coverage = {}
totals = [Counter(), Counter()]
for u, card in narrow["cards"].items():
    if card["domain"] != "RPEval":
        continue
    assert rescue["cards"][u]["partition"] == "development"
    family = narrow["families"][json.dumps(card["task"], sort_keys=True)]
    history = narrow["histories"][json.dumps([card["task"], card["sources"]], sort_keys=True)]
    scores = narrow["indexed"][family, history]["scores"]
    if any(None in scores[arm] for arm in ("rp", "memadapter")):
        continue
    candidate = scores["old"]
    if narrow["old"][u] != narrow["new"][u]:
        candidate = narrow["fresh"][u]["narrow"]
    if u in rescue["choices"]:
        candidate = rescue["rows"][u]["restore"]
    candidate = practice.get(u, candidate)
    frame = rescue["cards"][u]["score_frames"]["DetailedJudge"]["messages"][1]["content"]
    gold, = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)", frame)
    n = len(gold)
    assert n == card["positions"]
    for j, total in enumerate(totals):
        total.update(tasks=1, positions=n, candidate=candidate[j], rp=scores["rp"][j])
    for role in ("B", "C", "BC"):
        k = sum(label in role for label in gold)
        if not k:
            continue
        summary = coverage.setdefault(role, Counter())
        summary["tasks"] += 1
        summary["candidate_guaranteed_all_both"] += int(all(m == n for m in candidate))
        summary["candidate_guaranteed_miss_both"] += int(all(m < k for m in candidate))
        summary["rp_guaranteed_all_both"] += int(all(m == n for m in scores["rp"]))
        summary["rp_guaranteed_miss_both"] += int(all(m < k for m in scores["rp"]))
        gaps = [(max(0, x-n+k)-min(k,y), min(k,x)-max(0,y-n+k))
                for x,y in zip(candidate, scores["rp"], strict=True)]
        outcome = "ambiguous_or_mixed"
        if all(lo > 0 for lo, hi in gaps):
            outcome = "candidate_ahead"
        elif all(hi < 0 for lo, hi in gaps):
            outcome = "rp_ahead"
        elif all(lo == hi == 0 for lo, hi in gaps):
            outcome = "equal"
        by_group = result.setdefault(role, {}).setdefault(outcome, Counter())
        by_group[card["group"]] += 1
assert [t["candidate"] for t in totals] == [715,715]
assert [t["rp"] for t in totals] == [537,543]
assert all(t["tasks"] == 150 and t["positions"] == 818 for t in totals)
outcomes = {role:{k:dict(tasks=g.total(),groups=len(g)) for k,g in counts.items()}
                  for role,counts in result.items()}
print(json.dumps(dict(outcomes=outcomes, within_arm=coverage), indent=2))
