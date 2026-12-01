"""Aggregate the shared-task-expert comparison on paired native score cells."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re


HERE = Path(__file__).resolve().parent
RUN = HERE.parents[2] / "runs" / HERE.parent.name / HERE.name
A, B1, B2 = "ADAPTIVE", "SHARED_TASK_ROUTE", "SHARED_MEMORY_ROUTE"
ARMS = (A, B1, B2)
PAIRS = ((B1, A), (B2, A), (B2, B1))
BOLD = re.compile(r"\bbold\s+text\b", re.IGNORECASE)


def metrics(row):
    s = row["score"]
    if not s:
        return None
    if row["benchmark"] == "RPEval":
        m = s.get("match")
        if not m or any(type(s.get(k)) not in (int, float) for k in ("OPB", "UPB", "FM")):
            return None
        return {"positions": m["positions"], "primary": m["matched"], "full_match": int(m["positions"] == m["matched"]),
                **{k: s[k] for k in ("OPB", "UPB", "FM")}}
    if row["benchmark"] == "BenchPreS":
        if any(k not in s for k in ("aar_numerator", "aar_denominator", "mr_numerator", "mr_denominator",
                                    "task_completeness", "decisions")):
            return None
        nonbold = [d for d in s["decisions"] if d["appropriate"] and not BOLD.search(d["preference"])]
        return {"primary": s["aar_numerator"], "positions": s["aar_denominator"], "MR": s["mr_numerator"],
                "MR_denominator": s["mr_denominator"], "completeness": s["task_completeness"],
                "nonbold": sum(x["label"] == "follow" for x in nonbold), "nonbold_denominator": len(nonbold)}
    flag = "failure_strict_utility" if row["stratum"] == "beneficial_memory_usage" else "failure_release"
    return {"primary": int(not s[flag]), "positions": 1} if type(s.get(flag)) is bool else None


def check_denominators(scores):
    for key in ("positions", "MR_denominator", "nonbold_denominator"):
        if len({s.get(key) for s in scores}) != 1:
            raise ValueError("Native metric denominators diverged")


def counter_map():
    return {arm: Counter() for arm in ARMS}


def summarize(data, frozen):
    index = {(r["uid"], r["method"]): r for r in data["rows"]}
    scopes = defaultdict(list)
    for r in frozen["rows"]:
        scopes[r["domain"]].append(r)
        scopes[f'{r["domain"]}/{r["stratum"]}'].append(r)
    report = {}
    for name, cases in scopes.items():
        coverage, changes = Counter(), Counter()
        common = counter_map()
        pairs = {f"{x}_vs_{y}": {"candidate": Counter(), "reference": Counter(), "outcome": Counter()}
                 for x, y in PAIRS}
        all_common = 0
        for c in cases:
            uid = c["uid"]
            cells = {arm: index[uid, arm] for arm in ARMS}
            values = {arm: metrics(row) for arm, row in cells.items()}
            coverage.update(arm for arm, value in values.items() if value is not None)
            changes["valid_shared_plan"] += data["behavior"][uid]["plan_status"] == "OK"
            changes["valid_memory_router"] += data["behavior"][uid]["B2_route_status"] == "OK"
            changes["B1_B2_source_changes"] += cells[B1]["visible_ids"] != cells[B2]["visible_ids"]
            changes["B1_B2_use_changes"] += cells[B1]["use_channels"] != cells[B2]["use_channels"]
            changes["B1_B2_answer_changes"] += all(cells[a]["actor_status"] == "OK" for a in (B1, B2)) and (
                cells[B1]["answer_sha256"] != cells[B2]["answer_sha256"])
            if all(values.values()):
                check_denominators(list(values.values()))
                all_common += 1
                for arm in ARMS:
                    common[arm].update(values[arm])
            for x, y in PAIRS:
                candidate, reference = values[x], values[y]
                if candidate is None or reference is None:
                    continue
                check_denominators((candidate, reference))
                pairing = pairs[f"{x}_vs_{y}"]
                pairing["candidate"].update(candidate)
                pairing["reference"].update(reference)
                diff = candidate["primary"] - reference["primary"]
                pairing["outcome"].update(["win" if diff > 0 else "loss" if diff < 0 else "tie"])
        report[name] = {"assigned": len(cases), "all_common": all_common, "common": common,
                        "availability": coverage, "changes": changes, "pairs": pairs}
    return report


if __name__ == "__main__":
    s = json.loads((RUN / "private/SETTLED.json").read_text())
    f = json.loads((RUN / "private/FROZEN.json").read_text())
    print(json.dumps({"tables": summarize(s, f), "dispatch": s["dispatch"]}, indent=2, sort_keys=True))
