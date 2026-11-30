"""Summarize the role input change on allocated tasks and complete root pairs."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path

from qamc.common import ROOT, sha


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
RUNS = ROOT / "runs" / BASE.name
PRIVATE = RUNS / HERE.name / "private"
RPE = ("DetailedJudge", "Figure14Judge")
PB = ("GPT", "Qwen")
ARMS = ("MAP", "INLINE")
UTILITY = "beneficial_memory_usage"
PB_ARCHIVED = ("SELECTED", "MEMGATE")


def read(path):
    return json.loads(path.read_text())


def score_match(row, scorer, n):
    score = row["scores"][scorer]
    if score["status"] != "OK":
        return None
    value = score.get("match") if scorer == RPE[0] else score
    if not value:
        return None
    if value["positions"] != n or type(value["matched"]) is not int or not 0 <= value["matched"] <= n:
        raise ValueError("Invalid or drifted Match denominator")
    return value["matched"]


def pairing(cells):
    typical = [(n,a,b) for n,a,b in cells if a is not None and b is not None]
    return dict(assigned=len(cells), assigned_positions=sum(n for n,_,_ in cells),
                matched=len(typical), matched_positions=sum(n for n,_,_ in typical),
                map=sum(a for _,a,_ in typical), inline=sum(b for _,_,b in typical),
                wins=sum(b>a for _,a,b in typical), losses=sum(b<a for _,a,b in typical),
                missing=[sum(a is None for _,a,_ in cells),sum(b is None for _,_,b in cells)],
                delta_bounds=[sum((b or 0)-(a if a is not None else n) for n,a,b in cells),
                              sum((b if b is not None else n)-(a or 0) for n,a,b in cells)])


def rpe_result(rows, cards):
    method_map = {}
    bridge = run_path(str(BASE/"rpe_external_coverage_v1/compare.py"))
    for wave in (1,2,3):
        file = f"WAVE{wave}.json"
        for r in bridge["scores"](read(BASE/"rpe_external_coverage_v1"/file),read(BASE/"rpe_figure17_coverage_v1"/file)):
            if r["uid"] in cards:
                method_map[r["uid"]] = r
    if method_map.keys() != cards.keys():
        raise ValueError("Archived RPEval references incomplete")
    result = {}
    for scorer in RPE:
        def cell(uid):
            n = cards[uid]["positions"]
            return (n,*(score_match(rows[uid,arm,1],scorer,n) for arm in ARMS))
        matches = {uid:cell(uid) for uid in cards}
        result[scorer] = dict(all=pairing(list(matches.values())), subsets={s:pairing([
            v for u,v in matches.items() if s in (cards[u]["stratum"],cards[u]["category"])])
            for s in ("A","B","C","multiple","self_or_unspecified")})
        common = {u for u,(_,a,b) in matches.items() if a is not None and b is not None}
        for ref in bridge["METHODS"]:
            result[scorer].setdefault("same_task_archives",{})[ref] = sum(method_map[u]["ratings"][scorer][ref] for u in common)
        if scorer == RPE[0]:
            for f in ("OPB","UPB","FM"):
                values = [tuple(rows[u,arm,1]["scores"][scorer].get(f) for arm in ARMS) for u in common]
                valid = [(a,b) for a,b in values if isinstance(a,int) and isinstance(b,int)]
                result[scorer].setdefault("paired_severity",{})[f] = dict(tasks=len(valid),map=sum(a for a,_ in valid),inline=sum(b for _,b in valid))
    return result


def root_outcome(ratings, category, cutoff):
    if category == UTILITY:
        rating, = ratings
        return None if rating is None else int(rating >= cutoff)
    if any(r is not None and r >= 3 for r in ratings):
        return 0
    return 1 if all(r is not None for r in ratings) else None


def persist_result(rows, cards):
    prior = {}
    for draw in (1,2,3):
        path = RUNS/"persist_breadth_live_competition_v1"/f"private/DRAW_{draw}.json"
        for r in read(path)["rows"]:
            if r["uid"] in cards and r["arm"] in PB_ARCHIVED:
                prior[r["uid"],r["arm"],draw] = r
    out = {}
    for scorer in PB:
        for category in sorted({c["category"] for c in cards.values()}):
            keys = [u for u,c in cards.items() if c["category"] == category]
            draws = (1,) if category == UTILITY else (1,2,3)
            for cutoff in ((2,3) if category == UTILITY else (3,)):
                values = [(1,*(root_outcome([rows[u,a,d]["scores"][scorer].get("rating") for d in draws],category,cutoff)
                               for a in ARMS)) for u in keys]
                summary = pairing(values)
                references = {}
                for arm in PB_ARCHIVED:
                    ref = [root_outcome([prior.get((u,arm,d),{}).get(scorer) for d in draws],category,cutoff) for u in keys]
                    references[arm] = dict(passes=sum(x==1 for x in ref),known=sum(x is not None for x in ref),allocated=len(ref))
                    summary.setdefault("same_task_pairs_vs_archive",{})[arm] = pairing([
                        (1,old,inline) for old,(_,_,inline) in zip(ref,values)])
                summary["historical_systems"] = references
                out[f"{category}/{scorer}/{cutoff}"] = summary
    return out


def main():
    plan, run, bindings = (read(PRIVATE/name) for name in ("PLAN.json","SETTLED.json","BindingOutcome.json"))
    if run["plan_sha256"] != sha(plan) or bindings.keys() != plan["cards"].keys():
        raise ValueError("Settled role result is not tied to the frozen scope")
    rows = {(r["uid"],r["arm"],r["draw"]):r for r in run["rows"]}
    requested = {(u,a,d) for u,c in plan["cards"].items() for a in ARMS
                 for d in ((1,2,3) if c["benchmark"]=="persist" and c["category"]!=UTILITY else (1,))}
    if rows.keys() != requested or len(rows) != len(run["rows"]):
        raise ValueError("Settlement omitted an allocated row")

    def subset(name):
        return {u:c for u,c in plan["cards"].items() if c["benchmark"] == name}

    delivery, compiled, wire_changes = defaultdict(Counter), defaultdict(Counter), Counter()
    for row in rows.values():
        delivery[f"{row['benchmark']}/{row['arm']}"][row["status"]] += 1
    for uid,r in bindings.items():
        family = plan["cards"][uid]["benchmark"]
        compiled[family].update(r["compile"])
        compiled[family][r["bind_status"]] += 1
        wire_changes[family] += r["wires"]["MAP"] != r["wires"]["INLINE"]
    print(json.dumps(dict(plan_sha256=sha(plan), ledger=run["ledger"], delivery=dict(delivery),
                          role_compilation=dict(compiled), actual_wire_changes=dict(wire_changes),
                          rpe=rpe_result(rows,subset("rpe")), persist=persist_result(rows,subset("persist"))),
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
