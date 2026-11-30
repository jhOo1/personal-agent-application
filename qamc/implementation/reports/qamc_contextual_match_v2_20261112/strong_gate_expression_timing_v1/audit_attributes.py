"""Preserve valid attribute grades on tasks with a missing completeness score."""

from collections import Counter, defaultdict
import json

from qamc_benchpres_matched_fieldwise_audit import BOLD, archived_fields
from trial_timing import ARMS, PRIVATE, bench, read


def missing_attributes(rows, cases):
    pending = {(row["uid"], row["arm"]): {} for row in rows if row["score"] is None}
    for path in sorted((PRIVATE.parent / "BenchAttrs" / "visible").glob("*/record.json")):
        receipt = read(path)
        unit = receipt["unit"]
        arm, field = unit["method"].split(":", 1)
        key = unit["root_id"], arm
        if key in pending and receipt["status"] == "OK":
            pending[key][field] = read(path.with_name("response.json"))["answer"]
    qualified = {}
    for key, raw in pending.items():
        case = cases[key[0]]["case"]
        ref = read(bench.ROOT / case["evaluation_path"])
        attrs, complete = archived_fields({"raw_scores": raw, "actor_status": "OK"}, ref)
        if complete is not None or any(row["follow"] is None for row in attrs):
            continue
        appropriate = [row for row in attrs if row["appropriate"]]
        nonbold = [row for row in appropriate if not BOLD.search(row["attribute"])]
        inappropriate = [row for row in attrs if not row["appropriate"]]
        qualified[key] = {name: [sum(row["follow"] for row in cells), len(cells)]
                          for name, cells in (("aar", appropriate), ("nonbold", nonbold), ("mr", inappropriate))}
    return qualified


def audit(pin, result):
    cases = {item["case"]["uid"]: item for item in pin["rows"]}
    recovered = missing_attributes(result["rows"], cases)
    scores = {(row["uid"], row["arm"]): row["score"] for row in result["rows"]}
    scores.update(recovered)
    totals, common, of_profile = defaultdict(Counter), 0, defaultdict(Counter)
    for uid, item in cases.items():
        a, b = (scores[uid, arm] for arm in ARMS)
        if a is None or b is None:
            continue
        common += 1
        for key in ("aar", "nonbold", "mr"):
            if a[key][1] != b[key][1]:
                raise ValueError("attribute denominator drift")
            for arm, values in zip(ARMS, (a, b), strict=True):
                totals[arm].update({key: values[key][0], key + "_d": values[key][1]})
        of_profile[item["profile"]].update(roots=1, early_minus_late_nonbold=a["nonbold"][0] - b["nonbold"][0])
    return {"attribute_common": common, "recovered_without_completeness": len(recovered), "totals": totals,
            "profiles": list(of_profile.values()), "new_requests": 0}


if __name__ == "__main__":
    print(json.dumps(audit(read(PRIVATE / "FROZEN.json"), read(PRIVATE / "RESULTS.json")),
                     indent=2, sort_keys=True))
