"""Recompute joint criteria on exactly the paired equal-call letters; no new judging."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from summarize_run import HERE, load_panel, metrics, read

sys.path.insert(0,str(HERE.parent / "selectivity_withdrawal_v1"))
from attribute_contrasts import category


def analyze(repo):
    _, compiled, revised, gate, external = load_panel(repo)
    old = read(repo / "runs" / HERE.parent.name / "selectivity_withdrawal_v1/private/SETTLED.json")["rows"]
    groups = {r["uid"]: r["group"] for r in old}
    paired = defaultdict(list)
    decisions = defaultdict(Counter)
    for uid in sorted(groups):
        rows = [compiled.get(uid,gate[uid]), revised.get(uid,external[uid])]
        if any(metrics(r) is None for r in rows):
            continue
        left, right = [r["score"]["decisions"] for r in rows]
        assert [(d["preference"],d["appropriate"]) for d in left] == [(d["preference"],d["appropriate"]) for d in right]
        for a,b in zip(left,right):
            key = category(a["preference"]) + ("_applicable" if a["appropriate"] else "_inappropriate")
            decisions[key].update(positions=1, hybrid=int(a["label"]=="follow"), comparator=int(b["label"]=="follow"))
        for scope in ("all","without_name_or_bold","other_applicable_required"):
            keep = [i for i,d in enumerate(left) if scope=="all" or category(d["preference"])=="other"]
            if scope=="other_applicable_required" and not any(left[i]["appropriate"] for i in keep):
                continue
            passes = []
            for r in rows:
                s = r["score"]
                ok = all((s["decisions"][i]["label"]=="follow") == s["decisions"][i]["appropriate"] for i in keep)
                passes.append(int(ok and s["task_completeness"]==5))
            paired[scope].append((groups[uid],*passes))
    def totals(values):
        by_group = defaultdict(int)
        transition = Counter()
        for group,h,c in values:
            by_group[group] += h-c
            transition[f"{h}{c}"] += 1
        diff = sum(by_group.values())
        leave_one = [diff-v for v in by_group.values()]
        return dict(letters=len(values), hybrid=sum(v[1] for v in values), comparator=sum(v[2] for v in values),
                    transitions=transition, sorted_profile_differences=sorted(by_group.values()),
                    net_without_one_profile=[min(leave_one),max(leave_one)])
    result = {k:totals(v) for k,v in paired.items()}
    primary = read(HERE/"RESULTS.json")["full_two"]
    assert result["all"]["transitions"] == primary["joint_transitions"]
    return dict(criteria=result,attribute_decisions=decisions)


if __name__=="__main__":
    print(json.dumps(analyze(Path(sys.argv[1])),indent=2))
