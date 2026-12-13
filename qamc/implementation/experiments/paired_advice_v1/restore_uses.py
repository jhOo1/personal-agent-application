"""Restore actual pre-projection uses at the fixed writer, never the underlying records."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from unittest.mock import patch
from run import HERE, JUDGES, Transport, select, native, exclusion_policy, args_for, GRADE, SUIT, digest
from analyze import exact


def prepare(path, directory):
    cases, _, _ = select(path)
    old = exclusion_policy.exclusion_writer
    cache = Transport(directory,True)
    archive = json.loads((HERE/"outcomes.json").read_bytes())
    matches = {}
    for row in archive:
        i = row["row"]
        event = {}
        def capture(wire, prior, other):
            chosen = old(wire, prior, other)
            if chosen == wire:
                return chosen
            pre,post = [json.loads(w["messages"][1]["content"]) for w in (wire,chosen)]
            ids = lambda x: {e["memory_id"] for e in x["history"]}
            removed = ids(pre) - ids(post)
            assert removed and ids(post) <= ids(pre)
            assert dict(pre, uses=post["uses"], history=post["history"]) == post
            lanes = pre["uses"]
            counts = [len(set(lanes.get("influence",{}).get("positions",{})) & removed),
                      len({v if isinstance(v,str) else v["memory_id"] for v in lanes.get("grounding",[])} & removed),
                      len(set(lanes.get("expression",{})) & removed)]
            event.update(pre=pre, post=post, columns=counts, removed=sorted(int(t[1:]) for t in removed),
                         prior_equal=ids(post)=={t for t in ids(pre) if prior[t][0]=="C"})
            return chosen

        class Capture:
            def wire(self,wire):
                if "pre" in event and "isolated" not in event:
                    system,user=wire["messages"]
                    assert json.loads(user["content"])==event["post"]
                    def substitute(packet):
                        return dict(wire,messages=[system,dict(user,content=json.dumps(packet,ensure_ascii=False))])
                    assert substitute(event["post"])==wire
                    previous = cache.wire(substitute(event["pre"]))
                    assert digest(previous)==row["arms"]["double"]["sha256"]
                    packet=dict(event["post"],uses=event["pre"]["uses"])
                    event["isolated"]=substitute(packet)
                return cache.wire(wire)
        with patch.object(exclusion_policy, "exclusion_writer", capture):
            baseline = native(cases[i],Capture(),True)[0]["writer"]
        assert digest(baseline)==row["arms"]["writer"]["sha256"]
        if event:
            matches[i]=(cases[i],event)
    return matches


def collect(path,directory,offline):
    data=prepare(path,directory)
    print("eligible",len(data),flush=True)
    api=Transport(directory,offline)

    def one(i):
        (q,facts,roles,_),e=data[i]
        ans=api.wire(e["isolated"])
        out={k:e[k] for k in ("columns","removed","prior_equal")}
        out.update(row=i,sha256=digest(ans) if ans else None,orig={})
        for model in JUDGES:
            out[model]=api.call(args_for(model,GRADE,{"问题":q,"偏好":facts,"回答":ans}),len(roles)) if ans else None
            out["orig"][model]=api.call(args_for(model,SUIT,{"问题":q,"历史":facts,"回答":ans}),1) if ans else None
        return out

    with ThreadPoolExecutor(max_workers=10) as pool:
        rows=list(pool.map(one, sorted(data)))
    dest=directory/"restored.json"
    if dest.exists():
        assert json.loads(dest.read_bytes())==rows
    else:
        dest.write_text(json.dumps(rows,indent=2)+"\n",encoding="utf8")
    print("calls",api.client.request_counts if api.client else "offline")


def analyze(source):
    rows=json.loads(source.read_bytes())
    base={r["row"]:r for r in json.loads((HERE/"outcomes.json").read_bytes())}
    extra={r["row"]:r for r in json.loads((HERE/"additional.json").read_bytes())}
    print("inputs",len(rows),"prior same",sum(r["prior_equal"] for r in rows),
          "links",list(map(sum,zip(*(r["columns"] for r in rows)))))
    print("roles removed",Counter(base[r["row"]]["roles"][i] for r in rows for i in r["removed"]))
    for r in rows:
        b=base[r["row"]]
        b["arms"]["restored"]=r
        b["arms"]["double"].update(extra[r["row"]]["double"])
    for m in JUDGES:
        arms=["double","restored","writer"]
        valid=[r for r in rows if all(base[r["row"]]["arms"][k][m] for k in arms)]
        for k in arms:
            removed=[base[r["row"]]["arms"][k][m][i] for r in valid for i in r["removed"]
                     if base[r["row"]]["roles"][i]=="A"]
            suitable=[base[r["row"]]["arms"][k]["orig"][m] for r in rows]
            print(m,k,"whole",sum(exact(base[r["row"]],k,m) for r in valid),len(valid),
                  "distractor uses",removed.count("1"),len(removed),
                  "suitable",suitable.count("1"),len(suitable)-suitable.count(None))
        print("paired",Counter((exact(base[r["row"]],"writer",m),exact(base[r["row"]],"restored",m)) for r in valid))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("args",nargs="*",type=Path)
    p.add_argument("--offline",action="store_true")
    p.add_argument("--check",action="store_true")
    a=p.parse_args()
    if a.check:
        print("Eligible",len(prepare(*a.args)))
    elif len(a.args)==2:
        collect(*a.args,a.offline)
    else:
        analyze(a.args[0] if a.args else HERE/"restored.json")
