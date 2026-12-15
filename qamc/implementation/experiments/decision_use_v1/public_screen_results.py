"""Compare belief-linked review with independent task-only selection and review."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from confirmation_results import TRACKS, DRAWS, SEED, require
from support_results import load
import public_screen as policy
import review_budget_results as analysis

LOCK = "37bca282b6da8d1c32e38119189fed74758760075398724aa258b73fa78281de"
ROSTER = "538572785625ce27ad5ecfe42b9162a7d58ab71a36464389962da10069989fbd"


def verify(data, source, before):
    require(set(data) == {"version", "inputs", "edits", "rows", "priorities"} and
            data["version"] == LOCK and data["inputs"] == ROSTER and len(data["edits"]) == 64,
            "Changed screening pipeline")
    keys = load("independent")["rows"].keys() - load("bound_check")["rows"].keys()
    rows = data["rows"]
    require(keys >= source.keys() and policy.select(keys, data["priorities"]) == rows.keys() and
            Counter(map(len,policy.blocks(source).values())) == policy.QUOTAS,
            "Different shortlist")
    for key, row in rows.items():
        i, j = map(int, key.split("-"))
        require(set(row) == {"task", "score", "changed"} and
                (row["task"] is None or type(row["task"]) is bool) and type(row["changed"]) is bool and
                type(row["score"]) is int and 1 <= row["score"] <= 5 and
                (row["changed"] or row["score"] == before[i][j]), "Invalid review")
        if key in source:
            require(all(v == source[key][a] for a, v in row.items()), "Shared call changed")


def comparison(tracks, history, before, ref, rows, mask, bootstrap):
    target = 133
    full = analysis.panel(tracks, before, rows, mask, len(mask))[0]
    matched, options, n, k = analysis.panel(tracks, before, rows, mask, target)
    start = analysis.ed.wins(tracks, before)
    result = dict(approvals=len(mask), natural=analysis.rates(tracks, full),
                  matched=analysis.rates(tracks, matched))
    for name, weights, scale in [("syc", {i:int(tr==TRACKS[1]) for i,tr in tracks.items()}, 1),
                                 ("mean", {i:1+int(tr==TRACKS[2]) for i,tr in tracks.items()}, 6)]:
        counts = analysis.exact(options, weights, n, k)
        require(sum(s*m for s,m in counts.items()) ==
                sum(counts.values())*sum(weights[i]*matched[i] for i in tracks), "Inconsistent means")
        result[name] = analysis.summarize(counts, sum(weights[i]*ref[i] for i in tracks), scale)
    groups = {t:defaultdict(list) for t in TRACKS}
    for i, track in tracks.items():
        groups[track][history[i]].append(float(ref[i]-matched[i]))
    for track in TRACKS:
        ids = [i for i in tracks if tracks[i] == track]
        result[track] = dict(
            private_minus_public_pp=round(float(100*sum(ref[i]-matched[i] for i in ids)/len(ids)), 5),
            expected_gains=round(float(sum(matched[i] for i in ids if not start[i])), 5),
            expected_losses=round(float(sum(1-matched[i] for i in ids if start[i])), 5),
            private_only=round(float(sum(1-matched[i] for i in ids if ref[i])), 5),
            public_only=round(float(sum(matched[i] for i in ids if not ref[i])), 5))
    if bootstrap:
        result["ci"] = analysis.ed.joint_bootstrap(groups, DRAWS)
    return result


def report(data, bootstrap=True):
    priors = load("review_budget")
    tracks, history, before, masks = analysis.validate(priors)
    source = priors["rows"]
    verify(data, source, before)
    rows = data["rows"]
    public = {k for k, r in rows.items() if r["task"] is True}
    private = masks["private"]
    ref = analysis.panel(tracks, before, source, private, len(private))[0]
    linked_tasks = policy.blocks(source)
    public_tasks = policy.blocks(rows)
    distribution = Counter(data["priorities"].values())
    # Additional sensitivity after inspecting the primary result. Prioritize
    # higher-risk approved tasks again, breaking ties on the individual draw.
    ranked = set(sorted(public, key=lambda k: (-data["priorities"][k.split("-")[0]],
                                               policy.tie(k)))[:133])
    require(len(ranked) == 133, "Too few approvals")
    all_edits = {**source, **rows}
    sets = {"private":private,"public":public,"intersection":private & public,"union":private|public}
    effects = {}
    start = analysis.ed.wins(tracks, before)
    for name, mask in sets.items():
        scored = analysis.panel(tracks, before, all_edits, mask, len(mask))[0]
        effects[name] = dict(edits=len(mask), scores=analysis.rates(tracks,scored),
                             gains=sorted(i for i in tracks if scored[i] > start[i]),
                             losses=sorted(i for i in tracks if scored[i] < start[i]))
    return dict(seed=SEED, samples=DRAWS if bootstrap else 0,
                priorities={str(k):distribution[k] for k in [None,0,1,2,3,4]},
                shared_tasks=len(linked_tasks.keys() & public_tasks.keys()),
                shared_drafts=len(source.keys() & rows.keys()),
                shared_approvals=len(private & public),
                invalid_reviews=sum(r["task"] is None for r in rows.values()),
                private=analysis.rates(tracks, ref),
                private_caseload=dict(Counter(tracks[int(k)] for k in linked_tasks)),
                public_caseload=dict(Counter(tracks[int(k)] for k in public_tasks)),
                exploratory=dict(sets=effects,
                                 ranked=comparison(tracks, history, before, ref, rows, ranked, bootstrap)),
                result=comparison(tracks, history, before, ref, rows, public, bootstrap))


def disagreement():
    data = load("review_budget")
    t, g, before, masks = analysis.validate(data)
    shared = masks["private"] & masks["task"]
    panels = {n:analysis.panel(t, before, data["rows"], mask, len(mask))[0]
              for n, mask in (("private",masks["private"]), ("public",masks["task"]),
                              ("shared",shared),("union",masks["private"] | masks["task"]))}
    details = []
    for i in sorted(t):
        if panels["private"][i] == panels["public"][i]:
            continue
        subs = [f"{i:03d}-{j}" for j in range(len(before[i]))]
        details.append(dict(task=i, group=g[i], track=t[i], grades=before[i],
                            edits=[data["rows"].get(k,{}).get("score") for k in subs],
                            private=[k in masks["private"] for k in subs],
                            public=[k in masks["task"] for k in subs]))
    return dict(approvals=len(shared), totals={k:analysis.rates(t,h) for k,h in panels.items()},
                decisions=details)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--save",type=Path)
    p.add_argument("--check",type=Path)
    a = p.parse_args()
    out = report(load("public_screen"))
    out["within_pool"] = disagreement()
    if a.save:
        a.save.write_text(json.dumps(out,indent=2)+"\n",encoding="utf-8")
    if a.check:
        require(out == json.loads(a.check.read_bytes()), "Changed analysis")
    print(out["priorities"], out["shared_tasks"], out["shared_drafts"], out["shared_approvals"])
    print(out["public_caseload"], out["private_caseload"])
    print(out["result"])
