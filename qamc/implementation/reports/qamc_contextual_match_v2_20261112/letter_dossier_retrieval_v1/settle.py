from collections import Counter, defaultdict
from pathlib import Path
import json
import sys

from select_facts import select
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"hybrid_des2gen_comparison_v1"))
from replay import measure, read


def settle(repo):
    root = repo/"runs"/HERE.parent.name
    data = read(root/HERE.name/"private/SETTLED.json")
    prior = read(root/"letter_dossier_exposure_v1/private/SETTLED.json")
    panels = defaultdict(dict)
    for row in data["rows"] + prior["rows"]:
        assert row["method"] not in panels[row["uid"]]
        panels[row["uid"]][row["method"]] = row
    cards = read(root/"common_writer_composition_v1/private/FROZEN.json")["cards"]
    wires = {}
    for file in (root/HERE.name/"Writer/visible").glob("*/record.json"):
        record = read(file)
        wires[record["request_sha256"]] = read(file.with_name("request.json"))
    overlap = []
    totals = defaultdict(Counter)
    directions = Counter()
    changed_totals = defaultdict(Counter)
    coverage = Counter()
    for uid, pair in panels.items():
        assert set(pair)=={"RANKED","SHUFFLED","FULL","WITHDRAW"}
        facts = cards[uid]["task"]["facts"]
        packets = select(cards[uid]["task"]["query"],facts)
        for k, expecting in packets.items():
            wire = wires[pair[k]["actor_request_sha256"]]
            assert json.loads(wire["messages"][1]["content"])["fixed_facts"] == expecting
            assert len(expecting) == 12
        overlap.append(len(set(packets["RANKED"][4:]) & set(packets["SHUFFLED"][4:])))
        scores = {k:measure(r["score"]) for k,r in pair.items() if r.get("score")}
        for k in scores:
            coverage[k] += 1
        if len(scores)!=4:
            continue
        for k,v in scores.items():
            totals[k].update(v)
            if packets["RANKED"] != packets["SHUFFLED"]:
                changed_totals[k].update(v)
        for k in ("joint","complete","aar","mr"):
            a,b = scores["RANKED"][k], scores["SHUFFLED"][k]
            directions[k+("/higher" if a>b else "/lower" if a<b else "/same")] += 1
    ledger=data["ledger"]
    return dict(assigned=len(panels),grade_coverage=coverage,paired=directions["joint/higher"]+directions["joint/lower"]+directions["joint/same"],
                totals=totals,distinct_packet_totals=changed_totals,ranked_vs_random=directions,overlap_of_eight=sorted(overlap),
                calls=len(ledger),statuses=Counter(r["status"] for r in ledger),
                tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in ledger),
                unknown_usage=sum("total_tokens" not in (r.get("usage") or {}) for r in ledger))


if __name__=="__main__":
    print(json.dumps(settle(Path(sys.argv[1])),indent=2))
