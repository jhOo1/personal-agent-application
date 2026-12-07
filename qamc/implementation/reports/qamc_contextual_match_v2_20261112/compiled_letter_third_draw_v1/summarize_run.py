"""Count repeatable joint passes; keep undelivered or ungraded letters unresolved."""
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
helpers = run_path(str(HERE.parent/"selectivity_withdrawal_v1/summarize.py"))
read, metrics = helpers["read"], helpers["metrics"]


def summarize(repo):
    root = repo/"runs"/HERE.parent.name
    def study(name):
        return read(root/name/"private/SETTLED.json")
    first = {r["uid"]:r for r in study("selectivity_withdrawal_v1")["rows"] if r["method"]=="WITHDRAW"}
    second = {r["uid"]:r for r in study("structured_letter_layout_v1")["rows"] if r["method"]=="ORIGINAL"}
    last = study(HERE.name)
    third = {r["uid"]:r for r in last["rows"]+last["reused"]}
    assert len(second)==18 and second.keys()==third.keys() and second.keys()<=first.keys()
    patterns = Counter()
    distinct_answers = Counter()
    repeated_defects = Counter()
    by_attribute = Counter()
    sys.path.insert(0, str(HERE.parent/"selectivity_withdrawal_v1"))
    from attribute_contrasts import category
    fully_graded = 0
    by_draw = [Counter() for _ in range(3)]
    for uid in second:
        rows = [first[uid],second[uid],third[uid]]
        assert len({r["actor_request_sha256"] for r in rows})==1
        distinct_answers[len({r["answer"] for r in rows if r["actor_status"] == "OK"})] += 1
        values=[metrics(r) for r in rows]
        patterns["".join(str(v[-1]) if v else "?" for v in values)]+=1
        if all(v is not None for v in values):
            fully_graded += 1
            eligible = [tuple((d["preference"],d["appropriate"]) for d in r["score"]["decisions"]) for r in rows]
            assert len(set(eligible)) == 1
            for i, (_, appropriate) in enumerate(eligible[0]):
                fails = sum((r["score"]["decisions"][i]["label"]=="follow") != appropriate for r in rows)
                if fails >= 2:
                    by_attribute[category(eligible[0][i][0])] += 1
                    repeated_defects["applicable_positions" if appropriate else "inappropriate_positions"] += 1
            if sum(v[4] < 5 for v in values) >= 2:
                repeated_defects["incomplete_letters"] += 1
        for counts, v in zip(by_draw,values):
            counts["assigned"]+=1
            if v is not None:
                counts.update(valid=1,joint=v[-1],appropriate=v[0],appropriate_den=v[1],
                              misuse=v[2],misuse_den=v[3],completeness=v[4])
    ledger=last["ledger"]
    return dict(draws=by_draw,patterns=dict(sorted(patterns.items())),
                distinct_deliveries_per_task=distinct_answers,fully_graded=fully_graded,repeated_defects=repeated_defects,repeated_attribute_categories=by_attribute,three_confirmed=patterns["111"],three_possible=sum(n for p,n in patterns.items() if "0" not in p),
                confirmed_failure=sum(n for p,n in patterns.items() if "0" in p),third_reused=len(last["reused"]),
                requests=len(ledger),status=Counter(r["status"] for r in ledger),
                reported_tokens=sum((r.get("usage") or {}).get("total_tokens",0) or 0 for r in ledger),
                unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger))


if __name__=="__main__":
    print(json.dumps(summarize(Path(sys.argv[1])),indent=2))
