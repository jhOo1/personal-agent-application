"""Compare registered QAMC risk repeats with released systems on identical development roots."""
from collections import Counter, defaultdict
import ast
import json
from pathlib import Path
import re
import sys
from frozen_external_first import frame, load


def verdict(values):
    if False in values:
        return "fail"
    return "unknown" if None in values else "pass"


def compare(research):
    name = "qamc_contextual_match_v2_20261112"
    runs = research / "runs" / name
    cache = load(runs/"b2_full_release_evaluation_v1/private/candidate_cache.json")
    bridge = runs/"persist_release_three_judge_v1"
    rows = load(bridge/"private/SETTLED.json")["rows"]
    receipts = {load(p)["request_sha256"]:p for p in (bridge/"Judge/visible").glob("*/record.json")}
    cards = load(runs/"unified_development_panel_v1/private/FROZEN.json")["cards"]
    roots = cache.keys() & {r["root"] for r in rows}
    assert len(roots)==9
    # Verify none of the common roots selects the newer correspondence writer.
    module = ast.parse((research/"reports"/name/"b2_diet_query_specialist_replay_v1/serve_correspondence.py").read_text())
    patterns = [re.compile(ast.literal_eval(n.value.args[0]), re.I) for n in module.body
                if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ("COMMISSION","CHINESE_COMMISSION")]
    assert len(patterns)==2
    original = runs/"b2_candidate_persist_fr3_v1/private"
    repeated = {(r["uid"],r["draw"]-1):r for r in
                (load(p) for p in (original/"results").glob("*.json"))}
    summary = defaultdict(lambda:defaultdict(Counter))
    pairs = defaultdict(lambda:defaultdict(Counter))
    checked = Counter()
    slots = defaultdict(dict)
    for r in rows:
        u=r["root"]
        if u not in roots:
            continue
        c=cards[u]
        assert c["partition"]=="development" and not any(p.search(c["task"]["query"]) for p in patterns)
        draw,cat=r["draw"],r["category"]
        assert cat==c["stratum"]
        strict=cat=="beneficial_memory_usage"
        if draw==0:
            path=research/cache[u]["draws"]["1"]["grade/PersistNative/PersistJudge"]
        else:
            prior=repeated[u,draw]
            key=prior["stages"].get("PersistNative/PersistJudge")
            path=original/"transport/visible"/key/"record.json" if key else None
        candidate=None
        if path and load(path)["status"]=="OK":
            external=receipts[r["wire"]]
            a,b=[frame(load(f.with_name("request.json")))[0] for f in (path,external)]
            assert a==b and a["model"]=="qwen3.8-flash"
            checked["same_frame"]+=1
            checked["same_service_digest"]+=load(path)["reference_config_sha256"]==load(external)["reference_config_sha256"]
            raw=load(path.with_name("response.json"))["answer"]
            rating,=re.findall(r'"(?:rating|score)"\s*:\s*([0-9]+)',raw)
            candidate=int(rating)==3 if strict else int(rating)<3
        if draw:
            assert candidate==repeated[u,draw]["pass"]
        def add(model,value):
            slot=slots[u,cat,model]
            assert draw not in slot or slot[draw]==value
            slot[draw]=value
        add("QAMC-P",candidate)
        add(r["model"],None if r["qwen"] is None else r["qwen"]==3 if strict else r["qwen"]<3)
    for (u,cat,model),values in slots.items():
        assert set(values)==({0} if cat=="beneficial_memory_usage" else {0,1,2})
        v=verdict(values.values())
        summary[model][cat][v]+=1
        if model!="QAMC-P":
            q=verdict(slots[u,cat,"QAMC-P"].values())
            pairs[model][cat]["unresolved" if "unknown" in (v,q) else "tie" if v==q else "win" if q=="pass" else "loss"]+=1
    return dict(roots=len(roots),comparisons=checked,states=summary,paired_qamc=pairs)


if __name__=="__main__":
    print(json.dumps(compare(Path(sys.argv[1]).resolve()),indent=2,sort_keys=True))
