"""Exact descriptive references for the three observed withdrawals on exposed answers."""
from collections import Counter, defaultdict
from itertools import combinations, product
import json
from pathlib import Path


def summarize(tasks, choices, grades):
    saved = load_choices(choices)
    scores = {(u,a):v for u,a,v in grades}
    assigned = sorted(tasks)
    withdrawn = {u for u in assigned if saved[u] == "EMPTY"}
    baseline = sum(scores[u,"KEEP"] for u in assigned)
    delta = {u:scores[u,"EMPTY"]-scores[u,"KEEP"] for u in assigned}
    def distribution(subsets):
        return dict(sorted(Counter(baseline + sum(delta[u] for u in s) for s in subsets).items()))
    families = defaultdict(list)
    for u in assigned:
        t = tasks[u]
        family = json.dumps([t["query"],t["current_context"],t["fixed_facts"]],sort_keys=True)
        families[family].append(u)
    assert len(families)==8 and all(len(us)==2 for us in families.values())
    local = [list(combinations(us,len(set(us)&withdrawn))) for us in families.values()]
    return dict(observed=baseline+sum(delta[u] for u in withdrawn),withdrawn=len(withdrawn),
                all_assignments=distribution(combinations(assigned,len(withdrawn))),
                same_count_per_task=distribution((u for pair in assignment for u in pair)
                                                 for assignment in product(*local)))


def load_choices(rows):
    return {u:a for u,mode,a in rows if mode=="RECORD"}


if __name__ == "__main__":
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("development_tasks",type=Path)
    p.add_argument("private_run_root",type=Path)
    args=p.parse_args()
    read=lambda path:json.loads(path.read_bytes())
    print(json.dumps(summarize(read(args.development_tasks),
          read(args.private_run_root/"single_delegated_choice_v1/private/CHOICES.json"),
          read(args.private_run_root/"single_writer_exposure_v1/private/SETTLED.json")["grades"]),indent=2))
