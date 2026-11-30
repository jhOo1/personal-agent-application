"""Paired, group-sensitive view of the frozen RPEval score matrix."""
from collections import Counter, defaultdict
import json

from trial import HERE, METHODS, PRIVATE, detailed, q

FIELDS = ("detailed", "figure14")
PROTECT = {"detailed": ("OPB", "UPB", "FM"), "figure14": ("FB", "UPB", "LF")}


def is_protected(base, external, field):
    return all(type(base.get(k)) in (int,float) and type(external.get(k)) in (int,float)
               and external[k] <= base[k] for k in PROTECT[field])


def paired(anchors, peers):
    different = Counter()
    fixed = defaultdict(lambda:Counter())
    group_net = defaultdict(Counter)
    positive = []
    coverage = Counter()
    for uid, a in anchors.items():
        b = peers[uid]
        if not all(a[field] and b[field] for field in FIELDS):
            continue
        group = a["source_group"]
        stratum = a["stratum"]
        coverage[stratum] += 1
        vector = {f:b[f]["matched"]-a[f]["matched"] for f in FIELDS}
        signs = tuple((v>0)-(v<0) for v in vector.values())
        for s in (stratum, "all"):
            fixed[s]["same_sign"] += signs[0] == signs[1]
            fixed[s]["opposite_sign"] += signs[0]*signs[1] == -1
            fixed[s]["one_tie"] += (signs[0]==0) != (signs[1]==0)
            fixed[s]["both_win"] += signs == (1,1)
            fixed[s]["both_loss"] += signs == (-1,-1)
            fixed[s]["same_answer"] += a["answer_sha256"] == b["answer_sha256"]
            for f, delta in vector.items():
                group_net[s,group][f] += delta
        if a["answer_sha256"] != b["answer_sha256"]:
            different[stratum] += 1
        if min(vector.values()) >= 0 and max(vector.values()) > 0 and all(
                is_protected(a[f],b[f],f) for f in FIELDS):
            positive.append({"uid":uid,"group":group,"stratum":stratum,"delta":vector})
    groups = defaultdict(Counter)
    for (s,_), v in group_net.items():
        label = "both_positive" if min(v.values())>0 else "both_negative" if max(v.values())<0 else "mixed_or_tied"
        groups[s][label] += 1
    return dict(pairs=coverage,different_answer=different,signs=fixed,group_net_signs=groups,
                protected_upper_bound=dict(tasks=len(positive),groups=len({x["group"] for x in positive}),
                                           by_stratum=Counter(x["stratum"] for x in positive))), positive


def hidden_b_baseline():
    cards = q.read(PRIVATE/"HIDDEN_B_REVIEW_CARDS.json")
    uids = {r["uid"] for r in cards}
    depths = {r["uid"]:r for r in q.read(q.BASE/"ipe_c_two_endpoint_completion_v1/RESULTS.json")["rows"]
              if r["uid"] in uids}
    source_rows = {(r["uid"],r["method"]):r for r in q.read(
        q.BASE/"rpeval_formal_multi_coverage_v1/RESULT_ROWS.json") if r["uid"] in uids and r["method"] in METHODS[2:]}
    result = {}
    for method in METHODS[2:]:
        npos, ncases, base, alt = 0,0,0,0
        sums = {k:[0,0] for k in PROTECT["detailed"]}
        for uid, root in depths.items():
            p = len(root["labels"])
            b = detailed(root["scores"]["IPE_C"]["grade"],p)
            a = detailed(source_rows[uid,method]["native_fields"],p)
            if not b or not a:
                continue
            npos += p
            ncases += 1
            base += b["matched"]
            alt += a["matched"]
            for k in sums:
                if type(b[k]) is not int or type(a[k]) is not int:
                    raise ValueError("Missing or nonintegral archived severity")
                sums[k][0] += b[k]
                sums[k][1] += a[k]
        result[method] = dict(allotted=len(uids), paired_tasks=ncases,
                              positions=npos, match=[base,alt], severity=sums)
    return result


def main():
    rows = q.read(PRIVATE/"SETTLEMENT.json")
    by_method = {m:{r["uid"]:r for r in rows if r["method"] == m} for m in METHODS}
    summary, witnesses = {}, {}
    for m in METHODS[1:]:
        summary[m], witnesses[m] = paired(by_method["IPE_C"],by_method[m])
    q.probe.freeze(PRIVATE/"PROTECTED_GATE_CASES.json",witnesses)
    result = dict(against_ipe=summary,hidden_b_historical_detailed=hidden_b_baseline(),
                  model_calls=0, witness_scope="Score-only nomination; inspect behavior and grader disagreement before attributing gain")
    (HERE/"ANALYSIS.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")


if __name__ == "__main__":
    main()
