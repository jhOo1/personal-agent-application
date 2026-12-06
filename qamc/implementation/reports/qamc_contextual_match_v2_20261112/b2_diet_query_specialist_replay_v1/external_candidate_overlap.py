"""Join frozen development endpoints and planning trials by reconstructed public input groups."""
from collections import Counter
import json
from pathlib import Path
import sys

from program_family_replay import ARMS, TRACKS, directly_parsed_scores, read, records

HERE = Path(__file__).resolve().parent


def analyze(root):
    cards = read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    original = read(HERE.parent/"b2_same_task_delivery_v1/PAIRED_ROWS.json")
    corrected = read(HERE/"QWEN_WRITER_CORRECTION.json")["rows"]
    by_input = {}
    for r in corrected:
        by_input.setdefault((r["task"], r["task_history"]), []).append(r)
    tasks, inputs, scores = {}, {}, {}
    ordered = sorted(u for u,c in cards.items() if c["domain"] == "RPEval")
    assert len(ordered) == len(original) == len(corrected) == 151
    for uid, ref in zip(ordered, original, strict=True):
        card = cards[uid]
        q = json.dumps(card["task"], sort_keys=True)
        h = json.dumps([card["task"],card["sources"]], sort_keys=True)
        key = tasks.setdefault(q,len(tasks)+1), inputs.setdefault(h,len(inputs)+1)
        assert key == (ref["family"],ref["input_group"])
        matches = by_input[key]
        if len(matches) != 1:
            assert ref["stratum"] == "all_A"
            continue
        row, = matches
        assert (row["stratum"],row["positions"]) == (card["stratum"],card["positions"])
        for short,long in (("rp","RPR_PAPER_FULL"),("memadapter","RELEASED_MEMADAPTER")):
            assert row["scores"][short] == ref["scores"][long]
        scores[uid] = {k:row["scores"][k] for k in ("old","rp","memadapter")}
    roster = {r["unit"]["root_id"] for _,r in records(root/ARMS[0][1],"Writer")}
    assert len(roster)==len({cards[u]["group"] for u in roster})==25 and roster <= scores.keys()
    for name,folder,arm in ARMS:
        tables = [directly_parsed_scores(root/folder,t) for t in TRACKS]
        for u in roster:
            pair = [s.get((u,arm)) for s in tables]
            if all(x and x[1]==cards[u]["positions"] for x in pair):
                scores[u][name] = [x[0] for x in pair]
    internal = tuple(a[0] for a in ARMS)
    refs = ("old","rp","memadapter")
    ids = sorted(u for u in roster if all(k in scores[u] and None not in scores[u][k] for k in (*internal,*refs)))
    totals = {k:[sum(scores[u][k][t] for u in ids) for t in range(2)] for k in (*refs,*internal)}
    counts = {}
    for k in ("rp","memadapter"):
        stats = Counter()
        for u in ids:
            row = scores[u]
            for name, rivals in (("anchor",("old",)),("internal_pool",internal),("anchor_and_pool",("old",*internal))):
                gap = [row[k][t]-max(row[a][t] for a in rivals) for t in range(2)]
                stats[name+"_strict_both"] += min(gap)>0
                stats[name+"_no_worse_one_better"] += min(gap)>=0 and max(gap)>0
        counts[k]=stats
    all_refs = [u for u in sorted(roster) if all(None not in scores[u][k] for k in refs)]
    all_reference = dict(tasks=len(all_refs), positions=sum(cards[u]["positions"] for u in all_refs),
        totals={k:[sum(scores[u][k][t] for u in all_refs) for t in range(2)] for k in refs},
        strict_both_vs_anchor={k:sum(all(scores[u][k][t]>scores[u]["old"][t] for t in range(2))
            for u in all_refs) for k in refs[1:]})
    return dict(all_reference=all_reference, assigned=len(roster), common=len(ids), positions=sum(cards[u]["positions"] for u in ids),
                totals=totals, opportunities=counts,
                missing_by_endpoint={k:sum(k not in scores[u] or None in scores[u][k] for u in roster) for k in (*refs,*internal)})


if __name__=="__main__":
    print(json.dumps(analyze(Path(sys.argv[1])), indent=2,sort_keys=True))
