"""Two answer orders, one frozen reviewer and an exact original history per task."""
import json
import random
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from agreed_one_alignment import chosen_roles
from qamc.common import sha
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"formal_inventory_metadata_v1"))
from astra_api_review import review, valid, MODEL, PROMPT


def read(p):
    return json.loads(p.read_bytes())


def prepare(root, prepared):
    parent = root/"qamc_agreed_one_support_v1"
    wires = read(prepared)
    cards = read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    responses = {}
    for p in (parent/"Writer/visible").glob("*/record.json"):
        r = read(p)
        assert r["status"] == "OK" and sha(read(p.parent/"request.json")) == r["request_sha256"]
        responses[r["request_sha256"]] = read(p.parent/"response.json")["answer"]
    frozen = read(parent/"private/FROZEN.json")
    assert sorted([u,a,sha(w)] for u,arms in wires.items() for a,w in arms.items()) == frozen["digests"]
    jobs, keys = {}, {}
    for u, arms in wires.items():
        card = cards[u]
        answers = {a:responses[sha(w)] for a,w in arms.items()}
        for first, second in (("LOCAL","EMPTY"), ("EMPTY","LOCAL")):
            payload = dict(task=card["task"], history=[s["text"] for s in card["sources"]],
                           X=answers[first], Y=answers[second])
            ident = sha(payload)
            jobs[ident] = payload
            keys[u,first] = ident
    assert len(keys)==94
    return jobs, keys

def run(root, prepared, mode):
    jobs,keys=prepare(root,prepared)
    parent=root/"qamc_agreed_one_support_v1"
    dest=root/"agreed_one_blind_comparison_v1"
    wires=read(prepared)
    if mode=="run":
        dest.mkdir(parents=True,mode=0o700,exist_ok=False)
        order=list(jobs); random.Random(94361).shuffle(order)
        with ThreadPoolExecutor(6) as pool:
            list(pool.map(lambda k:review(jobs[k],dest/k),order))
        return
    assert mode == "report"
    roles=chosen_roles(root,wires)
    votes={};status=Counter();unknown_usage=0
    for k,payload in jobs.items():
        receipt=read(dest/k/"receipt.json")
        req=read(dest/k/"request.json")
        assert req["model"]==MODEL and req["messages"][0]["content"]==PROMPT
        assert json.loads(req["messages"][1]["content"])==payload
        status[receipt["status"]]+=1
        unknown_usage+=not receipt.get("usage")
        votes[k]="missing"
        if receipt["status"]=="valid":
            grade=read(dest/k/"rating.json")
            assert valid(grade,payload) and receipt["returned_model"]==MODEL
            votes[k]=grade["verdict"]
    outcomes=defaultdict(Counter)
    crossed=defaultdict(Counter)
    native=read(parent/"private/SETTLED.json")["grades"]
    for u in wires:
        decoded=[]
        for first,second in (("LOCAL","EMPTY"),("EMPTY","LOCAL")):
            v=votes[keys[u,first]]
            decoded.append({"X":first,"Y":second}.get(v,v))
        outcome=decoded[0] if decoded[0]==decoded[1] else "unresolved"
        if "missing" in decoded: outcome="missing"
        changes=[]
        for track in ("DetailedJudge","Figure14Judge"):
            pair=native[track][u]
            def matches(arm):
                record=pair[arm]
                assert record["status"]=="OK"
                return (record["match"] if track=="DetailedJudge" else record)["matched"]
            changes.append(matches("LOCAL")-matches("EMPTY"))
        if max(changes)<0: direction="both_negative"
        elif min(changes)>0: direction="both_positive"
        elif changes==[0,0]: direction="both_tie"
        else: direction="other"
        crossed[direction][outcome]+=1
        for k in ("all","selected_"+roles[u][1]):
            outcomes[k][outcome]+=1
    return dict(assigned=len(wires),calls=len(jobs),status=status,unknown_usage=unknown_usage,
                both_orders=outcomes, descriptive_native_cross=crossed)


if __name__=="__main__":
    value=run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
    if value is not None: print(json.dumps(value,sort_keys=True,indent=2))
