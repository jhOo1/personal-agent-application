"""Whole-task paired changes conditional on identical, independently regraded texts."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from confirmation_results import require, TRACKS, passed, DRAWS, SEED
from support_results import load
from assign_results import summarize_delta
import editor_access_results as main

LOCK = "1b5d0a31328d9fac180052a7acfd7f2edf20389e945884b20a7292af50ee4d10"
PRIMARY = "qwen3.8-flash-next"
EXTRA = ("glm-5.3-flash", "deepseek-flash")
# Decision type determines which field is used. References never select the edit.
ARMS = {"personal": ("flat", "existing"), "check": ("generic", "visible")}
POLICIES = {"draft": ("draft", "draft"), "fixed": ("flat", "generic"),
            "no_restore": ("existing", "generic"), "reveal": ("flat", "visible"),
            "both_removed": ("existing", "visible")}
CONTROLS = {"retention": "draft", "restore": "no_restore", "withhold": "reveal",
            "combined": "both_removed"}


def grade_view(t, draft, active, source):
    """Keep every sibling of each edited task and every text in the specified controls."""
    edited = {int(k[:3]) for k in active}
    roster = {}
    for i in sorted(edited):
        for j, rating in enumerate(draft[i]):
            key = f"{i:03d}-{j}"
            roster[key] = {"draft": rating}
            if key in active:
                for a in ARMS[active[key]]:
                    roster[key][a] = source[key]["scores"][a]
    require(len(roster) == 240 and Counter(t[i] for i in edited) == dict(zip(TRACKS, (20, 55, 15))),
            "Missing siblings")
    return roster


def validate(rows, reference, source, t):
    require(rows.keys() == reference.keys(), "Changed grading roster")
    for k, scores in rows.items():
        require(scores.keys() == reference[k].keys(), "Different answer set")
        hi = 3 if t[int(k[:3])] == TRACKS[-1] else 5
        seen = {}
        for a, x in scores.items():
            group = source[k]["groups"][a] if k in source else 0
            require(type(x) is int and 1 <= x <= hi and seen.setdefault(group, x) == x,
                    "Invalid or inconsistent repeated score")


def policy_hits(rows, t, draft, active, eligible):
    hits = {}
    for name, (personal, judgment) in POLICIES.items():
        # For unedited tasks use *only* the fact that their paired difference
        # equals zero. Their placeholder never enters an absolute score.
        h = dict.fromkeys(t, 0)
        for i in eligible:
            grades = []
            for j in range(len(draft[i])):
                k = f"{i:03d}-{j}"
                arm = {"personal": personal, "check": judgment, None: "draft"}[active.get(k)]
                grades.append(rows[k][arm])
            h[i] = int(passed(t[i], grades))
        hits[name] = h
    require(all(hits["fixed"][i] + hits["both_removed"][i] ==
                hits["no_restore"][i] + hits["reveal"][i] for i in t), "Overlapping task actions")
    return hits


def report(data, intervals=True):
    require(set(data) == {"version", "judges"} and data["version"] == LOCK and
            set(data["judges"]) == set(EXTRA), "Unexpected judging run")
    t, g, draft, facts, _, active = main.select(load("router_audit"))
    qwen = load("editor_access")
    main.validate(qwen, facts, active, draft, t)
    source = qwen["rows"]
    reference = grade_view(t, draft, active, source)
    edited = {int(k[:3]) for k in active}
    scoped = {name: {int(k[:3]) for k, path in active.items() if branch in (None, path)}
              for name, branch in [("retention", None), ("combined", None),
                                   ("restore", "personal"), ("withhold", "check")]}
    require(len(edited) == 90 and len({g[i] for i in edited}) == 83 and
            scoped["restore"].isdisjoint(scoped["withhold"]), "Unexpected task overlap")
    summaries = {}
    for judge, scores in {PRIMARY: reference, **data["judges"]}.items():
        validate(scores, reference, source, t)
        hits = policy_hits(scores, t, draft, active, edited)
        tasks = {a: [sum(h[i] for i in edited if t[i] == tr) for tr in TRACKS] for a, h in hits.items()}
        results = {}
        for name, before in CONTROLS.items():
            delta = summarize_delta(t, g, hits, "fixed", before, scoped[name], intervals)
            delta["flip"] = main.flip(t, g, {i:hits["fixed"][i] - hits[before][i] for i in t})
            if judge == PRIMARY and name != "combined" and intervals:
                old = load("editor_access_stats")["comparisons"][name]
                require(all(old[k] == delta[k] for k in delta), "Changed primary contrast")
            results[name] = delta
        summaries[judge] = dict(passes_on_edited=tasks, changes=results)
    directions = {}
    for name in CONTROLS:
        columns = [v["changes"][name] for v in summaries.values()]
        directions[name] = dict(all_positive=all(d["mean"] > 0 for d in columns),
            all_lower_above_zero=all(d["ci"]["mean"][0] > 0 for d in columns) if intervals else None,
            common_wins=sorted(set.intersection(*(set(d["gained"]) for d in columns))),
            common_losses=sorted(set.intersection(*(set(d["lost"]) for d in columns))))
    return dict(tasks=90, histories=83, draws_scored=240, changed=160, denominator=[200, 200, 100],
                denominator_histories=407, seed=SEED, resamples=DRAWS if intervals else 0,
                by_grader=summaries, agreement=directions)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger", nargs="?", type=Path, default=Path(__file__).with_name("access_grading.json"))
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    stats = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats, indent=1)+"\n", encoding="utf8", newline="\n")
    else:
        require(stats == load("access_grading_stats"), "Different results")
    for judge, values in stats["by_grader"].items():
        print(judge, values["passes_on_edited"])
        for name, d in values["changes"].items():
            print(name, len(d["gained"]), len(d["lost"]), d["mean"], d["ci"]["mean"])
    print(stats["agreement"])
