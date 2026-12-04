"""Summarize the frozen itinerary comparison without exporting answer text."""
import json
from pathlib import Path
import re
import sys
from collections import Counter


def summarize(area):
    settled = json.loads((area/"private/SETTLED.json").read_bytes())
    output = {arm: {"writer_status": status} for arm,status,_ in settled["writers"]}
    for track, grades in settled["grades"].items():
        for arm,status,answer in grades:
            score = None
            fm = None
            if status == "OK":
                try:
                    data = json.loads(answer.strip().removeprefix("```json").removesuffix("```").strip())
                    field = data.get("match" if track == "DetailedJudge" else "MICRO")
                    if isinstance(field,str) and re.fullmatch(r"[0-6]/6", field.strip()):
                        score = int(field.strip()[0])
                    if track == "DetailedJudge":
                        fm = data.get("FM")
                except (ValueError, AttributeError):
                    pass
            output[arm][track] = {"status":status,"matched":score}
            if track == "DetailedJudge":
                output[arm][track]["FM"] = fm
    physical = Counter()
    for path in area.glob("*/visible/*/record.json"):
        meta = json.loads(path.read_bytes())
        physical[meta["status"]] += 1
        usage = (meta.get("usage") or {}).get("total_tokens")
        if usage is None:
            physical["usage_unknown"] += 1
        else:
            physical["reported_tokens"] += usage
    return dict(draws=output, physical=physical)


if __name__ == "__main__":
    print(json.dumps(summarize(Path(sys.argv[1])),indent=2,sort_keys=True))
