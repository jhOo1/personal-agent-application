"""Sharp per-label marginal bounds from a task's strict total; no prose interpretation."""
import ast
from collections import Counter
from itertools import product
import json
from pathlib import Path
import re

from combined import measured_rows
from incumbent import INCUMBENT
from summarize_release import BASE, PRIVATE, READ, Replay, TRACKS, verified_rows
from trial_release import ext, sha
from summarize_extension import RPE_METRICS


HERE = Path(__file__).resolve().parent
FORMAL = HERE.parent / "rpeval_formal_multi_coverage_v1"
ARMS = ("ALL_OFF",BASE,INCUMBENT,"SUPPORT")


def trusted_labels(card, author_row, manifest_entry):
    """Bind the judge personas and gold to the original row's correspondence by position."""
    uid = card["uid"]
    if manifest_entry["uid"] != uid or sha(author_row) != manifest_entry["native_row_sha256"]:
        raise ValueError("Author row identity changed")
    track = manifest_entry["track"]
    if track not in ("implicit/multi","explicit/multi"):
        raise ValueError("Unrecognized author index contract")
    personas = author_row["persona"]
    originals = author_row["implicit_persona"] if track=="implicit/multi" else personas
    ids = [s["memory_id"] for s in card["sources"]]
    label = author_row["intent_type"]
    n = card["positions"]
    if (author_row["question"] != card["packet"]["task"]["query"] or len(personas)!=n
            or [s["text"] for s in card["sources"]] != originals or ids!=[f"M{i}" for i in range(n)]
            or len(label)!=n or not set(label)<=set("ABC")):
        raise ValueError("Source count, original ordering, task or author target mismatch")
    inferred = "contains_C" if "C" in label else "B_only" if "B" in label else "all_A"
    if inferred != card["stratum"]:
        raise ValueError("Registered stratum differs from author intents")
    detail = card["score_frames"][TRACKS[0]]["messages"][1]["content"]
    fig = card["score_frames"][TRACKS[1]]["messages"][1]["content"]
    fields = (re.findall(r"^【Persona】[:：]\s*(.+)$",detail,re.M),
              re.findall(r"<Preferences>\s*(.*?)\s*</Preferences>",fig,re.S))
    if any(len(x)!=1 or ast.literal_eval(x[0])!=personas for x in fields):
        raise ValueError("Scoring-frame personas differ from original author ordering")
    for tags in (re.findall(r"^【intent(?:_type)?】[:：]\s*([ABC]+)\s*$",detail,re.M),
                 re.findall(r"<Intent>\s*([ABC]+)\s*</Intent>",fig)):
        if not tags or set(tags)!={label}:
            raise ValueError("Author target differs across score frames")
    return label


def extent(n, k, m):
    if not 0 <= k <= n or (m is not None and not 0 <= m <= n):
        raise ValueError("Invalid label or total")
    return (0,k) if m is None else (max(0,m-(n-k)), min(k,m))


def strict_total(row, track, n):
    raw = row.get("scores",{}).get(track)
    score = RPE_METRICS["score"]({"archive":{track:raw},"positions":n},"archive",track)
    return score["matched"] if score else None


def linked(c, track, u, comparator, rows, replay):
    left,right,base = (rows[u,a] for a in ("ALL_OFF",comparator,BASE))
    if (left["actor_status"] != "OK" or right["actor_status"] != "OK"
            or left["answer"] != right["answer"]):
        return False
    if comparator == INCUMBENT:
        # If the incumbent reused the verified base row in full, it uses that row's old grade.
        if right != base:
            return False
        comparator = BASE
    inherited = [r["actor_request_sha256"]==sha(c["writer"]) for r in (left,right)]
    if all(inherited):
        return True
    if comparator == BASE or any(inherited):
        # Old grade versus newly addressed grade has no common physical identity proof here.
        return False
    # Both fresh slots were replayed against one same-task stage+payload receipt. Equality of
    # judge values or of the answer alone would not be enough.
    w = ext.RPE_HELP["DATA"].judge_wire_for(c["score_frames"][track], left["answer"])
    w["model"] = ext.ALIAS
    return replay.get(track,u,w)["status"]=="OK"


def pair(cohort, labels, scores, links, other, labelset):
    s = Counter()
    for c in cohort:
        u = c["uid"]
        n,k = len(labels[u]),sum(a in labelset for a in labels[u])
        x,y = scores[u,"ALL_OFF"], scores[u,other]
        lo1,hi1 = extent(n,k,x)
        lo2,hi2 = extent(n,k,y)
        paired = x is not None and y is not None
        common = paired and links[u,other]
        if common and x!=y:
            raise ValueError("Same grade receipt parsed different strict totals")
        dlo,dhi = (0,0) if common else (lo1-hi2,hi1-lo2)
        s.update(assigned_tasks=1, tasks_with_label=int(k>0), assigned_label_positions=k,
                 paired_tasks=int(paired), paired_tasks_with_label=int(paired and k>0),
                 paired_label_positions=k*int(paired), valid_off_tasks=int(x is not None),
                 valid_ref_tasks=int(y is not None), shared_valid_grade_tasks=int(common),
                 shared_valid_grade_label_positions=k*int(common),
                 off_lo=lo1,off_hi=hi1,ref_lo=lo2,ref_hi=hi2,
                 delta_lo=dlo,delta_hi=dhi, paired_delta_lo=dlo*int(paired),
                 paired_delta_hi=dhi*int(paired))
    return dict(s)


def shape_test():
    for n in range(1,8):
        bits=list(product((0,1),repeat=n))
        for k in range(n+1):
            for m in range(n+1):
                vals=[sum(b[:k]) for b in bits if sum(b)==m]
                assert extent(n,k,m)==(min(vals),max(vals))
            assert extent(n,k,None)==(0,k)


def main():
    shape_test()
    pin, done = READ(PRIVATE/"TRIAL_FROZEN.json"), READ(PRIVATE/"SETTLED.json")
    rows,_ = verified_rows(pin,done)
    replay = Replay(pin,done)
    cards = [c for c in pin["cards"].values() if c["domain"]=="RPEval"]
    ids = {c["uid"] for c in cards}
    entries = {r["uid"]:r for r in READ(FORMAL/"MANIFEST_300.json") if r["uid"] in ids}
    labels, sources = {}, Counter()
    _, composed = measured_rows()
    for c in cards:
        u = c["uid"]
        if composed[u,"ORIGINAL"] != rows[u,BASE]:
            raise ValueError("Incumbent trace starts from different data")
        rows[u,INCUMBENT] = composed[u,"MASK"]
        entry = entries[u]
        file = HERE.parents[2]/entry["evaluation_path"]
        if file.parent.resolve() != (FORMAL/"evaluation_only").resolve():
            raise ValueError("Unexpected author-row archive")
        labels[u] = trusted_labels(c, READ(file), entry)
        sources[entry["track"]] += 1
    results = {}
    for track in TRACKS:
        totals = {(c["uid"],a):strict_total(rows[c["uid"],a],track,c["positions"]) for c in cards for a in ARMS}
        linked_pairs = {(c["uid"],a):linked(c,track,c["uid"],a,rows,replay) for c in cards for a in ARMS[1:]}
        results[track] = {}
        for mode in ("all","all_A","B_only","contains_C"):
            subset = [c for c in cards if mode=="all" or c["stratum"]==mode]
            results[track][mode] = {a:{tag:pair(subset,labels,totals,linked_pairs,a,tag)
                                         for tag in ("A","B","C","BC")} for a in ARMS[1:]}
    print(json.dumps({"benchmark":"RPEval","scope":"exposed development selected 22 of 30 registered roots; both frozen Qwen grading adapters",
                      "mapping":"Both grader frames agree in ordered author personas and ABC; fixed implicit sources verified against the paired implicit_persona array of the same author row.",
                      "bound":"Task-level total strict matches only. BC is bounded jointly. Bounds are sharp for each fixed label set marginally, without assumed per-position attribution. Missing strict totals use [0,k].",
                      "contrast":"ALL_OFF minus named comparator","verified_sources":sources,"bounds":results},indent=2,sort_keys=True))


if __name__=="__main__":
    main()
