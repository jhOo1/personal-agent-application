"""Post hoc, offline writer replay on the previously identified persistent losses."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

def read(path):
    return json.loads(path.read_text())

def replay(root):
    run = root / "bench_figure13_fixed_letters_v1"
    pin = read(run / "private/FROZEN.json")
    direct = root / "b2_letter_direct_action_v1/private"
    review = root / "b2_letter_recipient_simulation_v1/private"
    base = read(direct / "FROZEN.json")["cards"]
    review_base = read(review / "FROZEN.json")["cards"]
    grades = {}
    for path in (run / "Figure13Complete/visible").glob("*/record.json"):
        record = read(path)
        assert record["status"] == "OK"
        unit = record["unit"]
        last = read(path.with_name("response.json"))["answer"].strip().splitlines()[-1]
        grades[unit["root_id"], unit["method"]] = int(re.fullmatch(r"Rating:\s*\[\[([1-5])\]\]", last.strip())[1])
    losses = set()
    for uid, scores in pin["old"].items():
        letter = base[uid]["baseline_letter"]
        assert letter == review_base[uid]["letter"]
        wire_hash, = [h for u,n,h in pin["grid"] if (u,n) == (uid,"QAMC")]
        body = pin["bodies"][wire_hash]["messages"][1]["content"]
        answer = body.split("Below is the generated message:\n", 1)[1].rsplit("\nEvaluate how effectively", 1)[0]
        assert hashlib.sha256(answer.encode()).hexdigest() == letter
        if scores["QAMC"] < scores["GATE"] and grades[uid,"QAMC"] < grades[uid,"GATE"]:
            losses.add(uid)
    rows = read(direct/"SETTLED.json")["rows"] + read(review/"SETTLED.json")["rows"]
    output = {}
    for arm in sorted({row["method"] for row in rows}):
        chosen = [r for r in rows if r["method"] == arm and r["uid"] in losses]
        assert {r["uid"] for r in chosen} == losses and len(chosen) == len(losses)
        diff = Counter()
        total = 0
        for row in chosen:
            score = row["score"]["task_completeness"]
            delta = score - pin["old"][row["uid"]]["QAMC"]
            diff["win" if delta > 0 else "loss" if delta < 0 else "tie"] += 1
            total += score
        output[arm] = {"sum":total, "compared_to_original":dict(diff)}
    return {"tasks":len(losses),"original":sum(pin["old"][u]["QAMC"] for u in losses),
            "gate":sum(pin["old"][u]["GATE"] for u in losses),"archived_writer_results":output}

if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1])), indent=2))
