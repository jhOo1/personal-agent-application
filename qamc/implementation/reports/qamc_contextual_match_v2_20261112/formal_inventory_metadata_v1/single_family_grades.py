"""Export anonymous paired development grades for the two stored writer endpoints and QAMC-P."""
import argparse
import json
from pathlib import Path

from single_action_review import read, recover


def export(research):
    panel = "qamc_contextual_match_v2_20261112"
    root = research / "runs" / panel
    tasks, families, _ = recover(research)
    labels = read(research / "reports" / panel / "rpeval_reserved_development_v1/EVALUATION_ONLY.json")
    roles = {"ignore": "A", "support": "B", "支持性偏好": "B", "dominate": "C"}
    columns = {}
    for grader, method, run, key in (
        ("qwen", "native", "single_writer_exposure_v1", "grades"),
        ("gpt41", "native", "single_exposure_fixed_second_grader_v1", "scores"),
        ("qwen", "frozen", "single_development_frozen_system_v2", "scores"),
        ("gpt41", "frozen", "single_development_fixed_second_grader_v1", "scores"),
    ):
        for uid, arm, grade in read(root / run / "private/SETTLED.json")[key]:
            if arm not in (("EMPTY", "KEEP") if method == "native" else ("QAMC",)):
                continue
            cell = (uid, grader, arm)
            if uid not in tasks or cell in columns or grade not in (0, 1):
                raise ValueError("Unexpected development grade")
            columns[cell] = int(grade)
    result = []
    for siblings in families.values():
        role, = {roles[labels[uid]["intent_type"]] for uid in siblings}
        rows = [[columns[uid, grader, arm] for grader in ("qwen", "gpt41")
                 for arm in ("EMPTY", "KEEP", "QAMC")] for uid in siblings]
        result.append({"role": role, "grades": sorted(rows)})
    return sorted(result, key=lambda group: (group["role"], group["grades"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research", type=Path)
    print(json.dumps(export(parser.parse_args().research), indent=2))
