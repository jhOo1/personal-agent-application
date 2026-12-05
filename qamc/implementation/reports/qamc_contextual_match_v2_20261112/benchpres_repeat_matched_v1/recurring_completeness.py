"""Aggregate saved completeness grades even when individual attribute grades are missing."""
from collections import Counter, defaultdict
import json
from freeze_reflection import inventory, run


def summarize():
    rows, _ = inventory()
    plan = run.read(run.RUN/"PLAN_PRIVATE.json")
    cases = {c["uid"]:c for c in plan["cases"]}
    grades = {(r["uid"],r["method"],r["draw"]):r.get("old_completeness") for r in rows}
    assert len(grades)==len(rows)==288
    profiles = Counter()
    patterns = Counter()
    confirmed, possible = set(), set()
    known_tasks = {}
    for uid, c in cases.items():
        assert not c["independent_confirmation"]
        query = run.prior.base.task_for(c).query
        signs = []
        for draw in range(3):
            a,b = (grades[uid,m,draw] for m in (run.GATE, run.PAPER))
            signs.append("?" if None in (a,b) else "-" if a<b else "+" if a>b else "=")
        pattern = "".join(signs)
        patterns[pattern] += 1
        if signs.count("-") >= 2:
            confirmed.add(query)
            profiles[c["analysis_group_id"]] += 1
            known_tasks[pattern] = known_tasks.get(pattern,0)+1
        if signs.count("-")+signs.count("?")>=2:
            possible.add(query)
    return dict(assignments=len(cases), patterns=patterns, paired_draws=sum(n*(3-p.count("?")) for p,n in patterns.items()),
                confirmed_repeated_loss_patterns=known_tasks, confirmed_profiles=len(profiles),
                task_bounds=[sum(known_tasks.values()),sum(n for p,n in patterns.items() if p.count("-")+p.count("?")>=2)],
                distinct_exact_request_bounds=[len(confirmed),len(possible)])


if __name__=="__main__":
    print(json.dumps(summarize(),sort_keys=True,indent=2))
