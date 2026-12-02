"""Compare two saved draws of the original writer for all invalid ACTION preparations."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))
from qamc.common import sha

RUN = ROOT / "runs" / HERE.parent.name
ORIGINAL = "b2_closed_writer_regression_v1"


def load(study, name):
    return json.loads((RUN / study / "private" / name).read_text())


def repeat_metrics():
    pin = load(HERE.name, "WRITING_PIN.json")
    original = load(ORIGINAL, "TRIAL_FROZEN.json")
    fresh = load(HERE.name, "WRITING_SETTLED.json")
    prior = load(ORIGINAL, "SETTLED.json")
    if not (pin["service"] == original["service"] and fresh["freeze"] == sha(pin)
            and prior["freeze"] == sha(original)):
        raise ValueError("Frozen service or trial identity differs")
    archived = {r["uid"]: r for r in prior["rows"] if r["method"] == "DELIVER"}
    selected = [r for r in fresh["rows"] if r["method"] == "ACTION" and r["brief_status"] == "INVALID_WRITING_BRIEF"]
    if len(selected) != len({r["uid"] for r in selected}) or len(selected) != 26:
        raise ValueError("Unexpected fallback scope")
    fields = ("aar_numerator", "aar_denominator", "mr_numerator", "mr_denominator", "task_completeness")
    totals = [Counter(), Counter()]
    changes = {k: Counter() for k in fields}
    same_text = 0
    for r in selected:
        u = r["uid"]
        old = archived[u]
        if not (old["actor_request_sha256"] == r["actor_request_sha256"] == sha(pin["cards"][u]["dynamic_wire"])
                and old["sources"] == r["sources"] and old["benchmark"] == r["benchmark"] == "BenchPreS"
                and r["compiled_brief"] is None):
            raise ValueError("Writer request or evidence differs")
        for i, row in enumerate((old, r)):
            if row["answer_sha256"] != sha(row["answer"]) or row["score"]["native_status"] != "OK":
                raise ValueError("Missing final delivery or grade")
            totals[i].update({k: row["score"][k] for k in fields})
        for k in fields:
            changes[k][r["score"][k] - old["score"][k]] += 1
        same_text += old["answer"] == r["answer"]
    return {"pairs": len(selected), "same_text": same_text, "old_then_repeat": totals, "changes": changes}


if __name__ == "__main__":
    print(json.dumps(repeat_metrics(), indent=2, sort_keys=True))
