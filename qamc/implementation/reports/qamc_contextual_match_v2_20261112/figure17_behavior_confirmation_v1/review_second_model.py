"""Run a separate reviewer after an observed outage of the primary route."""
import os
from pathlib import Path

from qamc.common import sha

from prepare_packets import OUT, read, write_once
from review_model import MODELS, build_cases, stage_run


def main():
    os.umask(0o077)
    root = OUT / "model_diagnostic"
    frozen = read(root / "FROZEN.json")
    if frozen["cases"] != build_cases() or tuple(frozen["routes"]) != MODELS:
        raise ValueError("Original masked comparison changed")
    records = [read(f) for f in (root / MODELS[0] / "Scope").glob("visible/*/record.json")]
    succeeded = sum(r["status"] == "OK" for r in records)
    failed = [r for r in records if r["status"] == "FAILED_DELIVERY_UNKNOWN"]
    if not succeeded or len(failed) < 2:
        raise ValueError("The independent second route requires a partial primary outage")
    marker = root / "INDEPENDENT_SECOND_REVIEW.json"
    if not marker.exists():
        write_once(root, marker.name, {
            "source_sha256": sha(frozen), "reviewer_sha256": sha(Path(__file__).read_bytes()),
            "transport_failures_before_second_review": sorted(r["request_sha256"] for r in failed),
            "extra_request_cap": 2 * len(frozen["cases"]), "no_cross_model_premises": True})
    elif read(marker)["source_sha256"] != sha(frozen):
        raise ValueError("Second reviewer input does not match the frozen source")
    scope, _ = stage_run(MODELS[1], "Scope", frozen["cases"])
    premises = {key: row["vote"] for key, row in scope.items() if row["status"] == "OK"}
    if premises:
        stage_run(MODELS[1], "Answers",
                  [case for case in frozen["cases"] if case["case"] in premises], premises)


if __name__ == "__main__":
    main()
