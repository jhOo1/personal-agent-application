"""Recover provable joint failures from archived fields on the two frozen reference paths."""
from collections import Counter
import hashlib
import json
import sys

from letter_pairing import summarize


def joint(attrs, comp):
    assert len(attrs) == 5
    checks = [None if comp is None else comp == 5]
    checks.extend(None if a["follow"] is None else a["follow"] == a["appropriate"] for a in attrs)
    return "0" if False in checks else "?" if None in checks else "1"


def audit(ctx):
    panel = ctx["panel"]
    original = panel["repo"] / "reports" / panel["here"].parent.name / "benchpres_repeat_matched_v1"
    sys.path.insert(0, str(original))
    from trace_partial_grades import fields
    from trace_misuse import jobs, run

    read = panel["read"]
    plan = panel["plan"]
    corrections = {}
    reasons = Counter()
    for i in range(len(plan["waves"])):
        area = panel["root"] / "benchpres_repeat_matched_v1" / f"wave-{i}"
        actors, judges = jobs(area, "ACTOR"), jobs(area, "JUDGE")
        for row in read(area / "RESULTS.json"):
            u = row["uid"]
            if u not in ctx["roster"] or row["score"] is not None or row["actor_status"] != "OK":
                continue
            case = ctx["cases"][u]
            ref = read(panel["repo"] / case["evaluation_path"])
            assert hashlib.sha256(json.dumps(ref, ensure_ascii=False, sort_keys=True).encode()).hexdigest() == case["evaluation_hash"]
            attrs, comp = fields(area, row, ref, run.prior.base.task_for(case).query,
                                 plan["protocols"]["grading"], actors, judges)
            value = joint(attrs, comp)
            arm = "gate" if row["method"] == panel["gate_name"] else "selectivity"
            assert row["method"] in (panel["gate_name"], panel["external_name"])
            reasons[arm + "/" + value] += 1
            if value != "?":
                corrections[u,row["replicate"],arm] = int(value)
    groups = {}
    for u in ctx["roster"]:
        shared = u in ctx["changed"] or u not in panel["compiled"]
        draws = []
        for j in range(3):
            values = []
            for arm in ("gate" if shared else "hybrid", "gate", "selectivity"):
                key = u,j,arm
                item = panel["scores"][key]
                values.append(corrections.get(key) if item is None else item["joint"])
            draws.append(values)
        groups.setdefault(ctx["cases"][u]["analysis_group_id"], []).append([shared,draws])
    rows = sorted([sorted(group, key=str) for group in groups.values()], key=str)
    return dict(partial_receipt_verdicts=reasons, gate=summarize(rows, 1), selectivity=summarize(rows, 2),
                rows=rows)
