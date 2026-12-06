"""Evaluate the fixed rule when either the incumbent draw or the candidate is resampled."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

from replay import BASE, choose
from transfer import metrics, read


def evaluate(repo):
    run = repo / "runs" / BASE
    native = {r["uid"]:r for r in read(run/"letter_direct_control_v1/private/SETTLED.json")["rows"]}
    direct = {r["uid"]:r for r in read(run/"letter_direct_brevity_v1/private/SETTLED.json")["rows"]}
    development = read(run/"common_writer_composition_v1/private/FROZEN.json")["cards"]
    gate = {r["uid"]:r for r in read(repo/"reports"/BASE/"paper_baseline_validation_156_v1/RESULT_ROWS.json")
            if r["method"]=="GEPA_SELECTED_BOUNDS"}
    assert native.keys()==direct.keys() and len(native)==9
    output = {}
    for uid in native:
        assert development[uid]["partition"]=="development"
        old, fresh, brief = gate[uid], native[uid], direct[uid]
        assert old["actor_request_sha256"]==fresh["actor_request_sha256"]
        for row, digest in ((old,development[uid]["reference_sha256"]["STRONG_GATE"]),
                            (fresh,fresh["answer_sha256"]), (brief,brief["answer_sha256"])):
            assert hashlib.sha256(row["answer"].encode()).hexdigest()==digest
        user, = [m["content"] for m in old["actor_request"]["messages"] if m["role"]=="user"]
        for name, anchor, candidate in (("old_to_fresh",old,fresh),("old_to_direct",old,brief),
                                         ("fresh_to_direct",fresh,brief)):
            accept = choose(user, anchor["answer"], candidate["answer"])
            totals = output.setdefault(name, Counter())
            a, b, c = [metrics(r) for r in (anchor,candidate,candidate if accept else anchor)]
            assert a and b and c and a[1:4:2]==b[1:4:2]
            totals.update(tasks=1, retained_candidate=int(accept), anchor_joint=a[-1],
                          candidate_joint=b[-1], guarded_joint=c[-1], gains=int(c[-1]>a[-1]),
                          losses=int(c[-1]<a[-1]), applicable=c[0], appropriate_total=c[1],
                          misuse=c[2], inappropriate_total=c[3], completeness=c[4])
    return output


if __name__=="__main__":
    print(json.dumps(evaluate(Path(sys.argv[1])), indent=2))
