"""Align fresh and archived scores on the same tasks, with denominator checks."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def load(path):
    return json.loads(path.read_bytes())


def archived_scores(cards):
    original = sorted(uid for uid,c in cards.items() if c["domain"]=="RPEval")
    refs = load(HERE.parent/"b2_same_task_delivery_v1/PAIRED_ROWS.json")
    corrected = load(HERE.parent/"b2_diet_query_specialist_replay_v1/QWEN_WRITER_CORRECTION.json")["rows"]
    ordered = sorted(zip(original,refs,strict=True),key=lambda v: (v[1]["family"],v[1]["input_group"],v[1]["stratum"]))
    anchors = {}
    for (uid,ref),r in zip(ordered,corrected,strict=True):
        assert (ref["family"],ref["input_group"],ref["positions"],ref["stratum"]) == (r["task"],r["task_history"],r["positions"],r["stratum"])
        assert ref["scores"]["RPR_PAPER_FULL"] == r["scores"]["rp"]
        assert ref["scores"]["RELEASED_MEMADAPTER"] == r["scores"]["memadapter"]
        anchors[uid] = r["scores"]
    return anchors


def compare(repo):
    root = repo / "runs" / HERE.parent.name
    run = root / HERE.name / "private"
    cards = load(root / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    anchors = archived_scores(cards)
    ids = sorted(u for u,a,_ in load(run/"FROZEN.json")["requests"] if a=="ordinary")
    fresh = load(run/"SETTLED.json")
    assert len(fresh["rows"]) == len(ids)
    results = {}
    for i,t in enumerate(("DetailedJudge","Figure14Judge")):
        for u,r in zip(ids,fresh["rows"],strict=True):
            assert r["positions"] == cards[u]["positions"]
            scores = {k:anchors[u][k][i] for k in ("old","rp","memadapter")}
            scores.update(r["scores"][t])
            for family in (str(r["family"]), "all"):
                f = results.setdefault(t,{}).setdefault(family,dict(assigned=0,common=0,positions=0,matched={},delta_bounds=[0,0]))
                f["assigned"] += 1
                ordinary, specified = scores["ordinary"], scores["specified"]
                n = r["positions"]
                f["delta_bounds"][0] += (specified if specified is not None else 0) - (ordinary if ordinary is not None else n)
                f["delta_bounds"][1] += (specified if specified is not None else n) - (ordinary if ordinary is not None else 0)
                if any(v is None for v in scores.values()):
                    continue
                f["common"] += 1
                f["positions"] += r["positions"]
                for k,v in scores.items():
                    assert 0 <= v <= r["positions"]
                    f["matched"][k] = f["matched"].get(k,0)+v
    return results


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1])),indent=2))
