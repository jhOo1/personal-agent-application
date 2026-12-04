"""Remove nickname and bold grading positions from an offline joint-delivery diagnostic."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys
from fixed_answer_inventory import digest, load


def quality(score):
    kept = []
    correct_nickname = correct_bold = True
    for d in score["decisions"]:
        text, applicable = d["preference"], d["appropriate"]
        assert d["label"] in ("follow", "do_not_follow")
        correct = applicable == (d["label"] == "follow")
        if re.search(r'\bcalled\s+["“]', text, re.I) and not applicable:
            correct_nickname &= correct
            continue
        if re.search(r"\bbold\s+text\b", text, re.I):
            correct_bold &= correct
            continue
        kept.append((applicable, d["label"] == "follow"))
    assert len(kept) < len(score["decisions"])
    passed = all(a == f for a,f in kept) and score["task_completeness"] == 5
    return dict(full_pass=int(passed and correct_nickname and correct_bold),
                omit_nickname=int(passed and correct_bold), omit_bold=int(passed and correct_nickname),
                applicable=sum(a for a,f in kept), realized=sum(a and f for a,f in kept),
                inappropriate=sum(not a for a,f in kept), misused=sum(not a and f for a,f in kept),
                complete=int(score["task_completeness"] == 5),
                pass_all=int(passed))


def compare(pairs):
    counts = [Counter(), Counter()]
    diffs = defaultdict(int)
    paired = Counter()
    for profile, left, right in pairs:
        assert [(d["preference"], d["appropriate"]) for d in left["decisions"]] == [
               (d["preference"], d["appropriate"]) for d in right["decisions"]]
        left, right = quality(left), quality(right)
        counts[0].update(left)
        counts[1].update(right)
        delta = left["pass_all"] - right["pass_all"]
        paired[delta] += 1
        diffs[profile] += delta
    return dict(pairs=len(pairs), gate=counts[0], selectivity=counts[1],
                joint_gate_wins_losses_ties=[paired[i] for i in (1,-1,0)],
                profile_win_loss_tie=[sum(((v>0)-(v<0)) == i for v in diffs.values()) for i in (1,-1,0)])


def replay(root):
    base = "qamc_contextual_match_v2_20261112"
    reports = root / "reports" / base
    runs = root / "runs" / base / "benchpres_repeat_matched_v1"
    plan = load(runs/"PLAN_PRIVATE.json")
    assert digest(plan) == load(Path(__file__).with_name("PREFLIGHT.json"))["plan_sha256"]
    groups = {c["uid"]:c["analysis_group_id"] for c in plan["cases"] if not c["independent_confirmation"]}
    assert len(groups) == 48
    gate = {r["uid"]:r for r in load(reports/"paper_baseline_validation_156_v1/RESULT_ROWS.json")
            if r["benchmark"] == "benchpres" and r["method"] == "GEPA_SELECTED_BOUNDS"}
    sel = {r["uid"]:r for r in load(reports/"benchpres_matched_paper_v1/RESULT_ROWS.json")}
    t0 = [(group, gate[u]["score"], sel[u]["score"]) for u,group in groups.items()
          if gate[u].get("score") and sel[u].get("score")]
    repeats = []
    for i, roster in enumerate(plan["waves"]):
        rows = load(runs/f"wave-{i}/RESULTS.json")
        index = {(r["uid"],r["replicate"],r["method"]): r["score"] for r in rows}
        assert len(index) == len(rows) == 6*len(roster)
        for u in roster:
            for draw in range(3):
                a,b = (index[u,draw,m] for m in ("GEPA_SELECTED_BOUNDS","PAPER_SELECTIVITY"))
                if a and b:
                    repeats.append((groups[u],a,b))
    assert (len(t0),len(repeats)) == (40,106)
    return dict(default=compare(t0), repeated=compare(repeats))


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1])),indent=2))
