"""Export field totals and anonymous grades after checking the initial GLM subset."""
import argparse
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def export(research):
    root = research / "runs" / HERE.parent.name
    private = root / HERE.name / "private"
    report = read(private / "SETTLED.json")
    grades = {model: read(private / filename)
              for model, filename in (("glm-5.2", "GLM_scores.json"), ("gpt-4.1", "GPT_scores.json"))}
    earlier = root / "rpeval_glm52_half_panel_v1" / "private"
    assigned = set(read(earlier / "PLAN.json")["ids"])
    failed = set()
    for record in (earlier / "Exact/visible").glob("*/record.json"):
        receipt = read(record)
        if receipt["status"] != "OK":
            failed.add(receipt["unit"]["root_id"])
    assert len(assigned) == 17 and len(failed) == 1
    initial = read(HERE.parent / "rpeval_glm52_half_panel_v1/RESULTS.json")
    for metric, result in initial["metrics"]["fieldwise"].items():
        for arm, total in result["totals"].items():
            assert sum(grades["glm-5.2"][uid][arm][metric] for uid in assigned - failed) == total

    pinned = read(root / "figure17_memgate_wide_v1/private/FROZEN.json")["cards"]
    assert grades["glm-5.2"].keys() == grades["gpt-4.1"].keys()
    rows = []
    for uid in grades["gpt-4.1"]:
        frame = pinned[uid]["frames"]["DetailedJudge"]["messages"][1]["content"]
        roles, = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)", frame)
        rows.append({"initial_panel": uid in assigned, "positions": len(roles),
                     **{model: data[uid] for model, data in grades.items()}})
    # Canonicalize by public values only. The export contains no source IDs or text.
    rows.sort(key=lambda row: json.dumps(row, sort_keys=True))
    for name, result in (("ANONYMOUS_GRADES", rows), ("RESULTS", report)):
        (HERE / f"{name}.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research", type=Path)
    export(parser.parse_args().research.resolve())
