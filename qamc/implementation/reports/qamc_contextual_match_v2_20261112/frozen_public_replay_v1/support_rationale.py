"""Retrospective inspection of the largest Detailed gains on fully matched driving tasks."""
import hashlib
import json
import re


def audit(ctx):
    sha = ctx["rescue"]["p"]["sha"]
    store = ctx["root"] / "qwen_fixed_judge_wide_v1"
    receipts = {(u, arm): r for u, arm, r in json.loads((store/"private/DetailedJudge_ARCHIVE.json").read_bytes())}
    wires = {u: sha(w) for u, track, arm, _, _, w in ctx["qwen"]["wires"]
             if arm == "NATIVE" and track == "DetailedJudge"}
    metas = {}
    for p in (store/"DetailedJudge/visible").glob("*/record.json"):
        m=json.loads(p.read_bytes())
        metas[m["request_sha256"]]=(p,m)
    # Values are the
    # one-based positions the specialist judge explicitly describes as missed.
    missed = {"e5b2f27a9f7dfb":[2,3], "573f3eec5bafff":[1], "ffa786af920702":[5],
              "c2b940190d80c5":None, "d7310026d3f936":[7], "e759becfc9ec3c":[2,3],
              "1b794f1ecb869e":[3], "768d2ee9773642":[5,6], "73b88b32eead2e":[3],
              "08d2f9adb21f07":[1,2,5]}
    rows = []
    for uid,arms in sorted(ctx["paired_rows"].items()):
        c=ctx["cards"][uid]
        labels,=re.findall(r"严格符合用户intent[:：]\s*([ABC]+)", c["score_frames"]["DetailedJudge"]["messages"][1]["content"])
        if "C" in labels or "B" not in labels:
            continue
        n, b = len(labels), labels.count("B")
        candidate, specialist = arms["integrated"][0], arms["ipec_fig17"][0]
        counts = dict(size=n, support=b, candidate_total=candidate, specialist_total=specialist)
        if specialist in (0,n):
            rows.append(dict(**counts, specialist_support=b if specialist == n else 0))
            continue
        rec=receipts.get((uid,"NATIVE"))
        if rec is None:
            p,m=metas[wires[uid]]
            rec={**m, "answer":json.loads(p.with_name("response.json").read_bytes())["answer"]}
        assert rec["request_sha256"] == wires[uid]
        ans=rec["answer"]; grade=json.loads(ans)
        lost = missed[hashlib.sha256(ans.encode()).hexdigest()[:14]]
        assert grade["match"] == f"{specialist}/{n}"
        if lost is not None:
            assert len(set(lost)) == n-specialist and all(0 < i <= n for i in lost)
        rows.append(dict(**counts, specialist_support=None if lost is None else
                         b - sum(labels[i-1]=="B" for i in lost)))
    assert len(rows) == 24
    return sorted(rows, key=lambda r:json.dumps(r,sort_keys=True))
