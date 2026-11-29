"""Does the amendment actually select a different answer on an earlier deployment?"""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

from design import trigger


def read(p):
    return json.loads(p.read_text())


def digest(w):
    return hashlib.sha256(json.dumps(w,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def compare(root):
    family="qamc_contextual_match_v2_20261112"
    archive=root/"reports"/family/"persist_author_controls_v2"
    cases={r["uid"]:r for r in read(archive/"PLAN.json")["cases"]}
    assert len(cases)==60 and all(c["role"]=="DEV" for c in cases.values())
    wires={}
    signals={}
    for p in sorted((archive/"waves").glob("*.json")):
        for r in read(p)["rows"]:
            if r["method"]!="PB_GEPA":continue
            uid=r["uid"]
            q,m=r["view"]["query"],r["view"]["original_memory_texts"]
            assert r["actor_request"]["messages"][-1]["content"]==q
            signals[uid]=trigger(q,m)
            if signals[uid][1]:
                wires[uid]=dict(r["actor_request"],max_tokens=8192)
    assert signals.keys()==cases.keys()
    trial=root/"runs"/family/"persist_memadapter_release_v1"
    rows=read(trial/"private/DRAW_1.json")["rows"]
    roots={r["uid"] for r in rows}
    assert len(roots)==29
    bank={digest(x["request"]):x["request"] for x in read(trial/"private/D1Actor_MANIFEST.json")["units"]}
    out={}
    for uid in roots & wires.keys():
        wire=wires[uid]
        code=digest(wire)
        assert bank[code]==wire
        candidates=[p for p in (trial/"D1Actor/visible").glob("*/record.json")
                    if read(p)["request_sha256"]==code]
        record,=candidates
        assert read(record)["status"]=="OK" and read(record.parent/"request.json")==wire
        # Bind the same answer to the BREADTH branch via the released private deployment logic.
        # The case inspector below reproduces the route and exact physical sample independently.
        script=root/"reports"/family/"persist_memadapter_release_v1/case_answers.sh"
        inventory=json.loads(subprocess.check_output(["bash",str(script.resolve())],text=True))
        prefix=uid.split("/")[-1][:8]
        entry=inventory[prefix]["arms"]["BREADTH"]
        answer=read(record.parent/"response.json")["answer"]
        assert entry["actor_digest"]==code and entry["answer"]==answer and answer
        out[prefix]={r["arm"]:{j:r[j] for j in ("GPT","Qwen")} for r in rows if r["uid"]==uid}
    return dict(all_previously_exposed_roots=len(cases),prior_deployment_roots=len(roots),
                all_triggers=[u.split("/")[-1][:8] for u,s in signals.items() if s[0]],earlier_full_breadth=out)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("research_checkout",type=Path)
    print(json.dumps(compare(p.parse_args().research_checkout),indent=2))
