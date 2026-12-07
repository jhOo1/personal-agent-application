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
    notes = {
        "3a59d155e30c9644badb1e1b3af69edf1665e126ca702b0e643dc4e32c55117a": None,
        "f3ca6b60c708dabbfb87333bc53db49e9bb38b6d1db7d0a76066084f9508e400": [1, 2, 3],
        "4b4109331a92ba5adfb766e66534002dfd0adc8e96a0e47f947250ae4ea664ea": [3, 4, 6],
        "5298df8232e651fe15c9991cf561e6765d919a371b551dbc9921f0509ba29081": [1, 2, 5],
    }
    rank = []
    for uid, arms in ctx["paired_rows"].items():
        card = ctx["cards"][uid]
        labels, = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)", card["score_frames"]["DetailedJudge"]["messages"][1]["content"])
        if "C" in labels and arms["integrated"][0] == len(labels):
            rank.append((len(labels) - arms["ipec_fig17"][0], uid, labels))
    rows = []
    for lost, uid, labels in sorted(rank, key=lambda item: (-item[0], item[1]))[:4]:
        receipt = receipts.get((uid, "NATIVE"))
        if receipt is None:
            for path in (store / "DetailedJudge/visible").glob("*/record.json"):
                meta = json.loads(path.read_bytes())
                if meta["request_sha256"] == wires[uid]:
                    receipt = {**meta, "answer": json.loads(path.with_name("response.json").read_bytes())["answer"]}
                    break
        assert receipt["request_sha256"] == wires[uid] and receipt["status"] == "OK"
        answer = receipt["answer"]
        grade = json.loads(answer)
        assert grade["match"] == f"{len(labels)-lost}/{len(labels)}"
        positions = notes[hashlib.sha256(answer.encode()).hexdigest()]
        if positions is not None:
            assert len(set(positions)) == lost
        rows.append(dict(gain=lost, ignore=labels.count("A"), applicable=len(labels)-labels.count("A"),
                         recovered_roles=None if positions is None else [labels[i-1] for i in positions]))
    return rows
