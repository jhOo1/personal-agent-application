"""Complete the matched development letter selection with delivered candidates only."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

from partial_letter_bounds import verdict
from recipient_select import FORMAT, MODEL, PROMPTS, inventory, jobs, review, run, sha, valid


def main(dispatch):
    draws, _ = inventory()
    dest = run.RUN.with_name("ordinary_remaining_letters_v1")
    if dispatch:
        dest.mkdir(mode=0o700, exist_ok=False)
    pools = {}
    wires = {}
    manifests = {}
    for uid in sorted({r["uid"] for r in draws}):
        six = [r for r in draws if r["uid"] == uid]
        if all(r["old_strict_score"] for r in six):
            continue
        for method in (run.GATE,run.PAPER):
            rows = sorted([r for r in six if r["method"] == method and r["answer"]],key=lambda r:(sha(r["answer"]),r["draw"]))
            key = (uid,method)
            pools[key] = rows
            if len(rows)<2:
                continue
            wave = rows[0]["wave"]
            if wave not in manifests:
                manifests[wave] = jobs(run.RUN/f"wave-{wave}", "ACTOR")
            msgs = [manifests[wave][uid,method,r["draw"],"Actor"]["request"]["messages"] for r in rows]
            assert all(m==msgs[0] for m in msgs)
            form = FORMAT if len(rows)==3 else FORMAT.replace("1, 2, or 3","1 or 2")
            wires[key] = (dict(writing_instructions=msgs[0],letters=[r["answer"] for r in rows]),PROMPTS["ordinary"]+form)
    assert len(pools)==32 and len(wires)==19
    def within(result,data):
        return isinstance(result,dict) and type(result.get("choice")) is int and 1<=result["choice"]<=len(data["letters"]) and valid(result,data)
    if dispatch:
        def send(key):
            data,prompt=wires[key]
            review(data,dest/sha(key),prompt,within,model=MODEL)
        with ThreadPoolExecutor(6) as pool:
            list(pool.map(send,sorted(wires)))
    totals = {"gate":Counter(),"selectivity":Counter()}
    usage=Counter()
    for key,rows in pools.items():
        out=totals["gate" if key[1]==run.GATE else "selectivity"]
        if not rows:
            out["no_delivery"]+=1
            continue
        row=min(rows,key=lambda r:r["draw"])
        if key in wires:
            data,prompt=wires[key]
            path=dest/sha(key)
            req,receipt=(run.read(path/n) for n in ("request.json","receipt.json"))
            assert req["model"]==MODEL and req["messages"][0]["content"]==prompt and json.loads(req["messages"][1]["content"])==data
            if receipt["status"]=="valid" and receipt.get("returned_model")==MODEL:
                result=run.read(path/"rating.json")
                assert within(result,data)
                row=rows[result["choice"]-1]
            else:
                out["fallback"]+=1
            usage["tokens"]+=(receipt.get("usage") or {}).get("total_tokens",0)
            usage["missing"]+=not receipt.get("usage")
        out[verdict(row,False)]+=1
    old=run.read(Path(__file__).with_name("POOL_COMPARISON.json"))["totals"]
    full={m:[old[m]["selected_joint"]+t["1"],old[m]["selected_joint"]+t["1"]+t["?"]] for m,t in totals.items()}
    a,b=full["gate"],full["selectivity"]
    return dict(assigned=48,additional_calls=len(wires),remaining=totals,full_pass_bounds=full,net_bounds=[a[0]-b[1],a[1]-b[0]],usage=usage)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--dispatch",action="store_true")
    print(json.dumps(main(parser.parse_args().dispatch),indent=2,sort_keys=True))
