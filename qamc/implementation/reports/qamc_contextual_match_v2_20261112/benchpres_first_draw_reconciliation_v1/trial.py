"""Reconcile selected first draws from two existing development comparisons."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from runpy import run_path
import sys


HERE = Path(__file__).resolve().parent
RESEARCH = Path(sys.argv[1]).resolve()
RUNS = RESEARCH / "runs" / HERE.parent.name
ARMS = ("qamc", "qamc_render", "plain", "enhanced")


def read(path):
    return json.loads(path.read_bytes())


def settled(study):
    return read(RUNS / study / "private/RESULT.json")


def load_old():
    directory = HERE.parent / "frozen_letter_external_comparison_v1"
    comparer = run_path(str(directory / "trial.py"))
    sys.path.insert(0, str(HERE.parent / "compiled_letter_brevity_delegation_v1"))
    saved_policy = sys.modules.pop("policy", None)
    try:
        with redirect_stdout(StringIO()):
            controls = comparer["comparable_rows"]()
    finally:
        sys.modules.pop("policy", None)
        if saved_policy is not None:
            sys.modules["policy"] = saved_policy

    extract = run_path(str(HERE.parent / "hybrid_des2gen_comparison_v1/replay.py"))
    adjustments = {}
    for uid, info, card, rows in extract["development_rows"](RESEARCH):
        control = controls[uid]
        assert card["task"] == control["task"] and card["sources"] == control["sources"]
        assert info["group"] == control["group"]
        raw = rows["des"]
        grade = (raw or {}).get("score")
        if grade is not None and rows["formatted"].get("score") is not None:
            targets = lambda score: [(x["preference"], x["appropriate"]) for x in score["decisions"]]
            assert targets(grade) == targets(rows["formatted"]["score"])
        adjustments[uid] = grade
    assert len(controls) == len(adjustments) == 31 and controls.keys() == adjustments.keys()
    return controls, adjustments


def reconcile():
    sys.path.insert(0, str(HERE.parent / "benchpres_compiled_render_v1"))
    with redirect_stdout(StringIO()):
        renderer = run_path(str(HERE.parent / "benchpres_compiled_render_v1/trial.py"))
        _, _, registered, originals = renderer["enrollment"]()
    replay = settled("benchpres_compiled_render_v1")
    assert replay["summary"]["passes_gate"]
    original = {(x["uid"], x["method"]): x for x in registered}
    scored = {(x["uid"], x["method"]): x for x in replay["rows"]}
    assert len(original) == len(scored) == len(originals) == 6 and original.keys() == scored.keys()
    used = set()
    normalize = fresh["native"]

    def apply_renderer(uid, label, score):
        key = uid, label
        if key not in scored:
            assert key not in originals
            return score
        assert key not in used and scored[key]["answer"] == original[key]["answer"]
        assert scored[key]["score"] is not None and originals[key] is not None
        assert normalize(originals[key]) == measure(score)
        used.add(key)
        return normalize(scored[key]["score"])


    old, old_plain = load_old()
    deliveries = settled("benchpres_fresh_external_extension_v1")["rows"]
    new = {(r["uid"], r["method"]): r for r in deliveries}
    caps, _, _ = fresh["enrollment"]()
    assert len(deliveries) == len(new) == 34 and not old.keys() & caps.keys()
    format_audit = settled("benchpres_format_dependency_v1")
    plain_changes = {r["uid"]: r for r in format_audit["targets"] if r["method"] == "plain"}
    assert len(plain_changes) == 1

    groups, rows = {}, {}
    for uid, control in old.items():
        base = control["scores"]["qamc"]
        adjusted = apply_renderer(uid, "archive0", base)
        rows[uid] = ("archive", dict(qamc=base, qamc_render=adjusted,
                                    plain=normalize(old_plain[uid]), enhanced=control["scores"]["des2gen"]))
        groups[uid] = control["group"]
    for uid, card in caps.items():
        base = normalize(new[uid, "qamc"]["score"])
        checked = normalize(new[uid, "des2gen"]["score"])
        plain = checked
        if format_audit["notes"][uid]["enhanced_changed"]:
            assert uid in plain_changes and plain_changes[uid]["answer"] != new[uid, "des2gen"]["answer"]
            plain = normalize(plain_changes[uid]["score"])
        adjusted = apply_renderer(uid, "fresh", base)
        rows[uid] = ("fresh", dict(qamc=base, qamc_render=adjusted, plain=plain, enhanced=checked))
        groups[uid] = card["group"]
    return rows, groups, Counter("archive" if k[1] == "archive0" else "fresh" for k in used)


def measure(cell):
    if cell is None:
        return None
    keys = ("joint", "aar", "aar_den", "mr", "mr_den", "nonbold", "nonbold_den", "completeness")
    return {key: cell[key] for key in keys}


def missing_bounds(rows, left, right):
    span = [0, 0]
    for row in rows:
        a, b = (None if row[k] is None else row[k]["joint"] for k in (left, right))
        span[0] += (a if a is not None else 0) - (b if b is not None else 1)
        span[1] += (a if a is not None else 1) - (b if b is not None else 0)
    return span


def summarize(rows, groups):
    totals = {}
    for scope in ("all", "archive", "fresh"):
        block = {uid: {k: measure(v) for k, v in score.items()}
                 for uid, (cohort, score) in rows.items() if scope in {"all", cohort}}
        common = {uid: cells for uid, cells in block.items() if all(cells.values())}
        assert common
        for cells in common.values():
            grades = list(cells.values())
            assert all(len({g[key] for g in grades}) == 1 for key in ("aar_den", "mr_den", "nonbold_den"))
        output = {arm: {
            metric: sum(cells[arm][metric] for cells in common.values())
            for metric in next(iter(common.values()))[arm]
        } for arm in ARMS}
        comparisons = {}
        for arm in ("plain", "enhanced"):
            deltas = defaultdict(int)
            wins = Counter()
            for u, c in common.items():
                diff = c["qamc_render"]["joint"] - c[arm]["joint"]
                wins.update([diff])
                deltas[groups[u]] += diff
            net = sum(deltas.values())
            comparisons[arm] = dict(wins=wins[1], losses=wins[-1], ties=wins[0],
                                    assigned_net_bounds=missing_bounds(block.values(), "qamc_render", arm),
                                    leave_one_profile_out=[min(net-v for v in deltas.values()),
                                                           max(net-v for v in deltas.values())])
        totals[scope] = dict(assigned=len(block), common=len(common),
                             common_profiles=len({groups[uid] for uid in common}),
                             resolved={arm: sum(row[arm] is not None for row in block.values()) for arm in ARMS},
                             totals=output, render_vs=comparisons)
    return totals


if __name__ == "__main__":
    fresh = run_path(str(HERE.parent / "benchpres_fresh_external_extension_v1/trial.py"))
    rows, groups, changed = reconcile()
    print(json.dumps(dict(results=summarize(rows, groups), scored_first_draw_edits=changed,
                          issued=0), indent=2))
