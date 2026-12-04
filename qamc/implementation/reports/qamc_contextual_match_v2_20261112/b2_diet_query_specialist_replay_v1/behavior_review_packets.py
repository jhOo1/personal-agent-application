"""Prepare private, method-masked pairs for independent behavioral review."""
import argparse
from collections import Counter
import json
from pathlib import Path
from secrets import token_bytes
from hashlib import sha256
import hmac
import os


def read(p):
    return json.loads(p.read_bytes())


def digest(wire):
    return sha256(json.dumps(wire, sort_keys=True, ensure_ascii=False, separators=(",",":")).encode()).hexdigest()


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("runs", type=Path)
parser.add_argument("destination", type=Path, help="New private directory outside Git")
args = parser.parse_args()
r = args.runs
cards = read(r/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
folder = r/"qamc_p_fixed_writer_history_v1"
grade = read(r/"qamc_p_fixed_writer_qwen_grading_v1/private/SETTLED.json")
arms = grade["writers"]
assert len(arms)==58
receipts = {}
for source in (folder,folder.with_name(folder.name+"_independent")):
    for p in sorted(source.glob("Writer*/visible/*/record.json")):
        meta=read(p)
        uid,arm = (meta["unit"][k] for k in ("root_id","method"))
        assert arm in arms[uid] and meta["status"] == arms[uid][arm]
        assert (uid,arm) not in receipts and meta["request_sha256"] == digest(read(p.with_name("request.json")))
        receipts[uid,arm] = read(p.with_name("response.json"))["answer"] if meta["status"]=="OK" else None
assert set(receipts)=={(uid,arm) for uid in arms for arm in ("KEEP","EMPTY")}
os.umask(0o077)
args.destination.mkdir(mode=0o700,parents=True,exist_ok=False)
reviewer = args.destination/"reviewer"
reviewer.mkdir()
seed=token_bytes(32)
def random_key(domain,uid):
    return hmac.new(seed,(domain+uid).encode(),"sha256").hexdigest()
keys=[]
views=[]
for i,uid in enumerate(sorted(arms,key=lambda u:random_key("order",u)),1):
    card=cards[uid]
    assert card["domain"]=="RPEval"
    order = ["KEEP","EMPTY"] if int(random_key("side",uid),16)%2 else ["EMPTY","KEEP"]
    missing = any(receipts[uid,a] is None for a in order)
    key = dict(item=i,uid=uid,X=order[0],Y=order[1],missing=missing)
    keys.append(key)
    if missing:
        continue
    views.append(dict(item=i,task=card["task"],sources=[m["text"] for m in card["sources"]],
                      X=receipts[uid,order[0]],Y=receipts[uid,order[1]]))
assert len(views)==56
(args.destination/"coordinator_key.json").write_text(json.dumps(keys,indent=2))
with (reviewer/"pairs.jsonl").open("w") as out:
    for view in views:
        out.write(json.dumps(view,ensure_ascii=False)+"\n")
(reviewer/"instructions.md").write_text("""Read each current request, the source records and both complete answers. Identify specific changes to what the user could do. For each answer quote the exact action or recommendation and the evidence that makes it helpful or harmful. Consider requirements, who is affected, feasible choices, and completeness. If an apparent benefit introduces another material harm, record both. Record X better, Y better, equivalent, mixed, or insufficient evidence, with a reason. Do not infer a preference from the method you suspect produced an answer. Do not look up benchmark labels or prior grades. Return the completed judgments to the coordinator.\n""")
print(json.dumps(dict(allocated=len(keys),readable=len(views),missing=len(keys)-len(views),groups=len({cards[u]["group"] for u in arms}))))
