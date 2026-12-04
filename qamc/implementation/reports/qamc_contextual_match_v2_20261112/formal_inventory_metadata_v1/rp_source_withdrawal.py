"""Replay physical withdrawal on constant-ID RP predictions using exposed writer pairs."""
from collections import Counter
import json
from pathlib import Path
import sys

from qamc.common import parse_object
from qamc.pa.core import Memory, PublicTask
from proposals.qamc_rpreasoner_paper.fusion import aggregate


def read(path):
    return json.loads(path.read_bytes())


def run(root):
    base = "qamc_contextual_match_v2_20261112"
    src = root/"reports"/base/"rpeval_reserved_development_v1"
    runs = root/"runs"/base
    cards = read(src/"PUBLIC_TASKS.json")
    assert len(cards)==16 and all("/reserve_dev_v1/" in u for u in cards)
    rows = [r for r in read(src/"RESULT_ROWS.json") if r["method"]=="RPR_PAPER_FULL"]
    choices = {}
    for row in rows:
        uid = row["uid"]
        if not all(row["statuses"].get(k)=="OK" for k in ("RPR_MLE","RPR_IPE")):
            continue
        card = cards[uid]
        memory, = card["memories"]
        task = PublicTask("",card["query"],(Memory(memory["memory_id"],memory["text"]),),
                          card["current_context"],tuple(card["fixed_facts"]))
        fused, = aggregate(task,*(parse_object(row["generation"][k]) for k in ("RPR_MLE","RPR_IPE")))
        choices[uid] = fused["policy"]
    exposure = {(u,a):v for u,a,v in read(runs/"single_writer_exposure_v1/private/SETTLED.json")["grades"]}
    parent = {(u,a):v for u,a,v in read(runs/"single_development_frozen_system_v2/private/SETTLED.json")["scores"]}
    labels = {r["uid"]:r["author_label"] for r in rows}
    native = {u:parent.get((u,"RP")) for u in choices}
    changed, = [r["uid"] for r in rows if r["uid"] in choices and
                r["compiled"]["aggregation"][0]["policy"] != choices[r["uid"]]]
    tie = read(runs/"single_rp_constant_tie_v1/private/SETTLED.json")
    assert tie["old_match"] == native[changed] and tie["new_match"] in (0,1)
    native[changed] = tie["new_match"]
    assert all(v in (0,1) for v in native.values())
    result = {}
    for label in "ABC":
        us = [u for u in choices if labels[u]==label]
        rowscores = [(exposure[u,"EMPTY" if choices[u]=="A" else "KEEP"],exposure[u,"KEEP"],parent[u,"QAMC"]) for u in us]
        result[label] = dict(allocated=sum(v==label for v in labels.values()), scored=len(us),
            predictions=Counter(choices[u] for u in us), routed=sum(r[0] for r in rowscores),
            native_rp=sum(native[u] for u in us),
            same_match_as_native=sum(r[0]==native[u] for u,r in zip(us,rowscores,strict=True)),
            always_keep=sum(r[1] for r in rowscores), frozen_parent=sum(r[2] for r in rowscores),
            wins_vs_keep=sum(a>b for a,b,_ in rowscores), losses_vs_keep=sum(a<b for a,b,_ in rowscores))
    return result


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1])),indent=2))
