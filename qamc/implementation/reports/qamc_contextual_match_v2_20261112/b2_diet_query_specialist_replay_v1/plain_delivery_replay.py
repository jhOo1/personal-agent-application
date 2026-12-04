"""Audit raw parent draws and replay the callable branch on matching frame receipts."""
from collections import Counter, defaultdict
import json
from commission_surface import requests
from plain_delivery import generate, plain_text
from qamc.common import sha
from replay import ROOT, HERE, read
from serve_correspondence import correspondence

parent=ROOT/"b2_direct_packet_v1/private"
pin=read(parent/"FROZEN.json")
assert sha(pin)==read(HERE.parent/"b2_direct_packet_v1/REGISTRATION.json")["freeze"]
cards=pin["cards"]
old=read(parent/"SETTLED.json")
assert old["freeze"]==sha(pin)
inventory=defaultdict(Counter)
for r in old["rows"]:
    if r["method"]!="GENERAL_ONE": continue
    c=cards[r["uid"]]
    s=inventory[c["domain"]]
    s["assigned"]+=1
    if r["actor_status"]=="OK":
        raw=r["raw_answer"]
        assert isinstance(raw,str) and sha(raw)==r["raw_answer_sha256"]
        s["bound_raw"]+=1
        s["exact_envelope"]+=plain_text(raw)!=raw

run=ROOT/"qamc_p_frame_deliveries_v1"
receipts={}
for path in (run/"private").glob("Generation*_ARCHIVE.json"):
    for _,_,r in read(path):
        receipts[r["request_sha256"]]=r
for path in run.glob("Generation*/visible/*/record.json"):
    r=read(path)
    h=sha(read(path.with_name("request.json")))
    assert h==r["request_sha256"] and r["status"]=="OK"
    receipts[h]=dict(status="OK",answer=read(path.with_name("response.json"))["answer"])
out=[]
for (uid,label), previous in read(run/"private/SETTLED.json")["answers"]:
    name,arm=label.split("/")
    card=cards[uid]
    q=requests(card["task"]["query"])[name][1]
    if correspondence(q)!=(arm=="letter"):continue
    task=dict(card["task"],query=q)
    raw_writer = []
    def callback(stage,wire):
        receipt = receipts[sha(wire)]
        if stage == "Writer":
            raw_writer.append(receipt["answer"])
        return receipt
    original=generate(task,card["sources"],callback,output_format="unspecified")
    assert original["answer"]==previous["answer"]
    explicit=generate(task,card["sources"],callback,output_format="plain_text")
    structured=generate(task,card["sources"],callback,output_format="json")
    assert original["answer"]==structured["answer"]
    if original["answer"] != explicit["answer"]:
        body = json.loads(raw_writer[0])["final_text"]
        delivered = explicit["answer"]
        assert delivered == body or (delivered.count("**") == 2 and delivered.replace("**", "") == body)
    out.append(dict(frame=name,arm=arm,changed=original["answer"]!=explicit["answer"],
                    retained_serialized_field=explicit["answer"].startswith('**{"final_text"')))
assert len(out)==4
print(json.dumps(dict(parent=inventory,production_frames=out),indent=2))
