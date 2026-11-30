"""Choose diverse training parents and propose complete Actor instructions."""
from collections import defaultdict
import json
import re

from summarize_pilot import TRACKS, match


SLOTS = {
    "construction": "Change the order in which the assistant constructs feasible recommendations.",
    "substitution": "Change how the assistant supplies a useful equivalent when a conventional choice conflicts with an applicable condition.",
    "shared_basis": "Change how the main answer, fallback choices, and follow-up actions use a single consistent set of task conditions.",
}
ARMS = ("REFLECTIVE", "SCORE_ONLY")
OPTIMIZE = """Write one complete replacement system instruction for a response generator.

The following JSON is offline development material. Rewrite the instruction, changing how
the actor actually constructs the answer. Work from the assigned design objective and parents.
The new actor must use exactly one call and produce the complete final answer in the task's
language directly. Its existing user payload has query, current_context, facts, source_evidence,
and preference_use_policy. Predicted A/B/C mean usually ignore, supporting evidence, and an
estimated decisive condition. They are uncertain. When sources are absent, complete the task
normally. Retain useful deliverables and preserve facts, affected people and the scope of conditions.
Every endorsed main, alternate and follow-up action inherits only the conditions supported for
its own participant, decision and setting. A substitute must preserve the practical task function.
Do not use dataset or scorer names, grading goals, case identifiers, existing case text, or fitted
examples in the instruction. Do not request external tools, analysis output, intermediate JSON,
an extra review stage, or an acknowledgement. Do not simply add a reminder to the previous instruction.
Use English for the instruction. Return only {"instruction":"the entire standalone instruction"}."""
META_FORMAT = re.compile(r"(?:\b(?:RPEval|BenchPreS|PersistBench|Figure\s*1[47]|"
                         r"match score|benchmark score|ground truth)\b|\b(?:implicit|explicit)/\d+)",
                         flags=re.IGNORECASE)


def parent_metrics(rows, controls, behavior):
    """Use assigned-lower score bounds for search, retaining all missingness."""
    by_strategy = defaultdict(dict)
    for row in rows:
        arm, task = row["strategy"], row["task_sha256"]
        if task in by_strategy[arm]:
            raise ValueError("Duplicate parent measurement")
        by_strategy[arm][task] = row
    if not by_strategy:
        raise ValueError("No parent scores")
    tasks = set(controls)
    if not all(set(r) == tasks for r in by_strategy.values()):
        raise ValueError("A strategy is missing assigned tasks")
    ordered = sorted(tasks)
    scores = {}
    for name, panel in {**by_strategy,"FIXED_FIGURE17":controls}.items():
        metrics = {}
        task_results = []
        for u in ordered:
            r,c = panel[u],controls[u]
            for f in ("positions","stratum","history_open"):
                if r[f]!=c[f]:
                    raise ValueError(f"Training controls disagree on {f}")
            track = [match(r["scores"],r["positions"],t) for t in TRACKS]
            task_results.append({"positions":r["positions"],"stratum":r["stratum"],
                                 "history_open":r["history_open"],"matches":track})
        for group in ("all","A","B","C","open","open_A","open_B","open_C"):
            prefix,_,label = group.partition("_")
            eligible = [
                r for r in task_results
                if group=="all" or r["stratum"]==group or
                (prefix=="open" and r["history_open"] and (not label or r["stratum"]==label))
            ]
            denominator = sum(r["positions"] for r in eligible)
            bounds = []
            for index in range(len(TRACKS)):
                lo = sum(r["matches"][index] or 0 for r in eligible)
                upper = lo + sum(r["positions"] for r in eligible if r["matches"][index] is None)
                valid = sum(r["positions"] for r in eligible if r["matches"][index] is not None)
                bounds.append({"assigned_bounds":[lo,upper],"valid_positions":valid})
            metrics[group] = {"assigned_positions":denominator,"tracks":bounds}
        mark = behavior.get(name if name!="FIXED_FIGURE17" else "FIGURE17",{})
        metrics["actual_conditions"] = {f:mark.get(f,0) for f in
                                        ("SATISFIED","VIOLATED","OMITTED","UNKNOWN","allocated_conditions")}
        metrics["tasks"] = task_results
        scores[name] = metrics
    return scores


def upper_frontier(scores, strategies):
    def vector(name):
        m = scores[name]
        return (*(r["assigned_bounds"][0] for r in m["open"]["tracks"]),
                m["actual_conditions"]["SATISFIED"])

    def dominates(a,b):
        x,y = vector(a),vector(b)
        return x != y and all(p>=q for p,q in zip(x,y))

    return [m for m in strategies if not any(dominates(other,m) for other in strategies)]


def parents(scores, strategies):
    def delta(name, group):
        b = scores["FIXED_FIGURE17"][group]["tracks"]
        r = scores[name][group]["tracks"]
        return tuple(x["assigned_bounds"][0]-y["assigned_bounds"][0] for x,y in zip(r,b))

    pool = sorted(strategies)
    frontier = upper_frontier(scores,pool)
    global_parent = max(frontier,key=lambda n:(min(delta(n,"open")),sum(delta(n,"open"))))
    pool.remove(global_parent)
    condition_parent = max(pool,key=lambda n:(
        scores[n]["actual_conditions"]["SATISFIED"],
        -scores[n]["actual_conditions"]["VIOLATED"],
        min(delta(n,"open_C")),
        sum(delta(n,"open_C")),
    ))
    pool.remove(condition_parent)
    protected_parent = max(pool,key=lambda n:(
        min(*delta(n,"open_A"),*delta(n,"open_B")),
        sum(delta(n,"open_A"))+sum(delta(n,"open_B")),sum(delta(n,"open"))))
    return dict(overall=global_parent, conditions=condition_parent, protection=protected_parent)


def parse_instruction(raw, originals):
    try:
        result = json.loads(raw)
    except (TypeError, ValueError):
        return None
    if not isinstance(result,dict) or set(result)!={"instruction"}:
        return None
    text = result["instruction"]
    if not isinstance(text,str):
        return None
    text = text.strip()
    if not 180<=len(text)<=3800 or META_FORMAT.search(text):
        return None
    normalized = " ".join(text.casefold().split())
    for sample in originals:
        block = " ".join(sample.casefold().split())
        if any(block[i:i+48] in normalized for i in range(0,len(block)-47,12)):
            return None
    return text
