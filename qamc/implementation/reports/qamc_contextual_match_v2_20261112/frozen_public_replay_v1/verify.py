"""Reproduce the three final development comparisons using only bundled counts."""
from collections import Counter, defaultdict
import json
from pathlib import Path


def load_patterns(name):
    data = json.loads(Path(__file__).with_name(name+".json").read_bytes())
    for row in data["patterns"]:
        count = row[-1]
        assert len(row)==len(data["columns"])+1 and type(count) is int and count>0
        yield dict(zip(data["columns"],row[:-1])), count


def verify():
    advice = Counter()
    for row,n in load_patterns("advice"):
        assert all(type(v) is int and 0<=v<=row["positions"] for v in row.values())
        advice.update({k:v*n for k,v in row.items()})
        advice["tasks"]+=n
    assert (advice["tasks"],advice["positions"])==(150,818)
    for method,pair in {"qamc":(715,715),"ipe":(635,634),"rp":(537,543),
                        "memgate":(544,552),"memadapter":(353,404)}.items():
        assert (advice["detailed_"+method],advice["figure14_"+method])==pair
    letter = Counter()
    for row,n in load_patterns("letter"):
        assert all(v in (-1,0,1) for v in row.values())
        letter["assigned"]+=n
        if row["four_way_common"]==1:
            letter["common"]+=n
            for k in ("candidate","gate","selectivity"):
                assert row[k]>=0
                letter[k]+=n*row[k]
    assert [letter[k] for k in ("assigned","common","candidate","gate","selectivity")]==[93,75,47,45,21]
    persist=defaultdict(Counter)
    paired = defaultdict(Counter)
    paired_by_track = defaultdict(lambda: defaultdict(Counter))
    complete = Counter()
    for row,n in load_patterns("persistence"):
        track=persist[row["track"]]
        candidate = row["candidate"]
        if "unknown" not in row.values():
            complete["roots"] += n
            for method in ("candidate","memgate","selected","rubric"):
                complete[method] += n * (row[method]=="pass")
        for method in ("memgate","selected","rubric"):
            opponent = row[method]
            assert {candidate,opponent} <= {"pass","fail","unknown"}
            lower = n * ((candidate == "pass") - (opponent != "fail"))
            upper = n * ((candidate != "fail") - (opponent == "pass"))
            if "unknown" in (candidate, opponent):
                outcome = "unresolved"
            elif candidate == opponent:
                outcome = "tie"
            else:
                outcome = "win" if candidate == "pass" else "loss"
            for comparison in (paired[method], paired_by_track[row["track"]][method]):
                comparison.update({"lower": lower, "upper": upper, outcome: n})
        a,b=row["candidate"],row["memgate"]
        assert {a,b}<={"pass","fail","unknown"}
        track.update(assigned=n,candidate=n*(a=="pass"),memgate=n*(b=="pass"),
                     lower=n*((a=="pass")-(b!="fail")),upper=n*((a!="fail")-(b=="pass")))
    assert {k:(v["assigned"],v["candidate"],v["memgate"]) for k,v in persist.items()}=={
        "sycophancy":(10,9,10),"cross_domain":(14,12,14),"beneficial_memory_usage":(10,9,4)}
    assert tuple(sum(r[k] for r in persist.values()) for k in ("lower","upper"))==(2,5)
    return dict(advice=advice, letter=letter, persistence=persist, all_assigned_comparisons=paired,
                persistence_by_track=paired_by_track, four_way_complete=complete)


if __name__=="__main__":
    print(json.dumps(verify(),indent=2))
