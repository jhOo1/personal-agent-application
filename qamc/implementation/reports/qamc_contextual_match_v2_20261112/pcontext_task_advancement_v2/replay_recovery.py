"""Report schema recovery separately from the frozen strict comparison."""
import json

from proposals.qamc_protocol_alignment.sampling import sampling_key
from qamc.common import sha
from recover_shape import RECOVERY
from replay import aggregate, read
from trial_v2 import PRIVATE


def recovery():
    rows = read(PRIVATE / "SETTLED.json")
    answers = read(RECOVERY / "ANSWERS.json")
    grades = read(RECOVERY / "SCORES.json")
    note = read(RECOVERY / "FORMAT.json")
    manifest = read(RECOVERY / "Grade_MANIFEST.json")
    unit, = manifest["units"]
    receipt = read(RECOVERY / "transport" / "visible" / sampling_key(unit["unit"]) / "record.json")
    assert receipt["request_sha256"] == sha(unit["request"])
    assert receipt["automatic_retries"] == 0
    assert unit["unit"]["root_id"] == note["recovered_root"] and unit["unit"]["method"] == "ASSEMBLED"
    assert set(grades["scores"]) <= set(answers)
    for row in rows:
        if row["root"] == note["recovered_root"] and row["arm"] == "ASSEMBLED":
            assert row["assembly_error"] and row["answer"] is None and row["score"] is None
            uid = row["case"]
            if uid in answers:
                row.update(answer=answers[uid], score=grades["scores"].get(uid), assembly_error=False)
    return {
        "result": aggregate(rows),
        "format": note,
        "recovery_only": {
            "requests": 1, "status": receipt["status"], "graded_cases": len(grades["scores"]),
            "reported_tokens": (receipt["usage"] or {}).get("total_tokens"),
        },
    }


if __name__ == "__main__":
    print(json.dumps(recovery(), indent=2, sort_keys=True))
