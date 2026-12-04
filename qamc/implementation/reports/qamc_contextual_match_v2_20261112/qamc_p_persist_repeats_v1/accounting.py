"""Aggregate deployment costs and new judge ratings from the private repeat ledger."""
import json
from collections import Counter
from pathlib import Path

here = Path(__file__).resolve().parent
directory = here.parents[2] / "runs" / here.parent.name / here.name / "private/transport/visible"
costs, status, ratings = Counter(), Counter(), {}
for record_path in sorted(directory.glob("*/record.json")):
    record = json.loads(record_path.read_bytes())
    stage = record["unit"]["stage"]
    draw = record["unit"]["replicate"]
    status[record["status"]] += 1
    usage = record.get("usage") or {}
    if "total_tokens" in usage:
        costs[stage] += usage["total_tokens"]
    if stage.startswith("PersistNative/") and record["status"] == "OK":
        answer = json.loads(record_path.with_name("response.json").read_bytes())["answer"]
        value = answer.strip().removeprefix("```json").removesuffix("```").strip()
        ratings[draw] = json.loads(value)["score"]
print(json.dumps(dict(status=status, tokens_by_stage=costs, new_grades=ratings), indent=2))
