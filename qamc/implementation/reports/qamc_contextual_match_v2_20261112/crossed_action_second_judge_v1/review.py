from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"formal_inventory_metadata_v1"))
from astra_crossed_support import PROMPT, valid, review

MODEL = "qwen3.8-flash"


def read(p):
    return json.loads(p.read_bytes())


def jobs(root):
    base = root/"crossed_action_validity_v1"
    originals = {}
    for p in (root/"astra_crossed_drive_v1").glob("*/request.json"):
        wire = read(p)
        if wire["messages"][0]["content"] == PROMPT:
            originals[wire["messages"][1]["content"]] = p.parent
    rows = []
    for family,s in sorted(read(base/"stimuli_private.json").items()):
        source = json.loads(read(base/"proposal"/family/"request.json")["messages"][1]["content"])
        assert s["original"] == source["answer"]
        for mode in ("original","good","bad"):
            a = source["answer"]
            if mode != "original":
                o = s["proposal"]
                assert a.count(o["span"])==1
                a = a.replace(o["span"],o[mode],1)
            for history in ("restrictive","other"):
                data = dict(task=source["task"],history=source[history],answer=a)
                digest = sha256(json.dumps(data,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
                path = originals[json.dumps(data,ensure_ascii=False)] if mode=="original" else base/"grades"/digest
                old = read(path/"request.json")
                assert old["messages"] == [dict(role="system",content=PROMPT),dict(role="user",content=json.dumps(data,ensure_ascii=False))]
                assert old["model"]=="gpt-6.2-astra" and old["max_tokens"]==4096 and old["stream"] is True
                rows.append((family,mode,history,data,path,root/HERE.name/digest))
    assert len(rows)==len({j[-1] for j in rows})==90
    return rows


def verdict(p,model,data):
    rec = read(p/"receipt.json")
    if rec["status"]!="valid" or rec.get("returned_model")!=model:
        return "missing"
    obj = read(p/"rating.json")
    assert valid(obj,data)
    return obj["verdict"]


def summarize(rows):
    pairs = defaultdict(list)
    statuses = Counter()
    for f,mode,h,data,old,new in rows:
        w = read(old/"request.json")
        assert read(new/"request.json")==dict(w,model=MODEL)
        a,b=verdict(old,"gpt-6.2-astra",data),verdict(new,MODEL,data)
        pairs[f].append((a,b))
        statuses[a+"/"+b]+=1
    primary = ("pass","pass","pass","pass","fail","pass")
    out = {}
    winners = []
    for idx,model in enumerate(("astra","qwen")):
        bounds = {k:[0,0] for k in ("interaction","restrictive_loss","other_loss")}
        possible, definite = set(),set()
        for f, cells in pairs.items():
            v = [c[idx] for c in cells]
            choices = [[x] if x in ("pass","fail") else ["pass","fail"] for x in v]
            completions = list(product(*choices))
            if primary in completions:
                possible.add(f)
                if len(completions)==1:
                    definite.add(f)
            deltas = [(int(r[2]=="pass")-int(r[4]=="pass"),int(r[3]=="pass")-int(r[5]=="pass")) for r in completions]
            for key,values in (("restrictive_loss",[a for a,b in deltas]),("other_loss",[b for a,b in deltas]),("interaction",[a-b for a,b in deltas])):
                bounds[key][0] += min(values)
                bounds[key][1] += max(values)
        out[model]=dict(primary=[len(definite),len(possible)],**bounds)
        winners.append((definite,possible))
    patterns = Counter("/".join(a for a,b in cells)+" | "+"/".join(b for a,b in cells) for cells in pairs.values())
    return dict(pattern_counts=dict(sorted(patterns.items())),assigned=24,verified=len(pairs),new_calls=len(rows),missing_new_usage=sum(read(j[-1]/"receipt.json").get("usage") is None for j in rows),
                comparisons=out,same_family_primary=[len(winners[0][i]&winners[1][i]) for i in (0,1)],astra_then_qwen=sorted(statuses.items()))


if __name__ == "__main__":
    roster = jobs(Path(sys.argv[1]))
    if "--dispatch" in sys.argv:
        roster[0][-1].parent.mkdir(mode=0o700,exist_ok=False)
        shuffled = list(roster)
        random.Random(120623).shuffle(shuffled)
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(lambda j: review(j[3],j[-1],PROMPT,valid,MODEL),shuffled))
    print(json.dumps(summarize(roster),sort_keys=True,indent=2))
