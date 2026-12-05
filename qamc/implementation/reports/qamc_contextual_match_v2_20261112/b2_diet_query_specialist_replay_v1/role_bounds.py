"""Replay role-specific partial identification from the fixed Detailed grades."""
import json
from collections import Counter, defaultdict
from pathlib import Path
import re
import sys


def load(path):
    return json.loads(path.read_bytes())


def replay(root):
    cards = load(root / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    pairs = load(root / "qamc_released_rubric_anchor_v1/private/SETTLED.json")["Detailed"]
    trial = root / "three_fixed_detailed_v1"
    for uid, arm, receipt in load(trial / "private/DetailedJudge_ARCHIVE.json"):
        pairs[uid][arm] = receipt
    for path in (trial / "DetailedJudge/visible").glob("*/record.json"):
        record = load(path)
        uid = record["unit"]["root_id"]
        assert "empty" not in pairs[uid]
        pairs[uid]["empty"] = dict(status=record["status"], answer=load(path.with_name("response.json"))["answer"])

    counts = defaultdict(Counter)
    totals = defaultdict(Counter)
    for uid, cells in pairs.items():
        card = cards[uid]
        frame = card["score_frames"]["DetailedJudge"]["messages"][-1]["content"]
        roles, = re.findall(r"严格符合用户intent:\s*([ABC]+)", frame)
        size = len(roles)
        assert size == card["positions"]
        try:
            grades = {}
            for arm, cell in cells.items():
                obj = json.loads(cell["answer"].strip().removeprefix("```json").removesuffix("```").strip())
                n, d = map(int, obj["match"].split("/"))
                if (cell["status"] == "OK" and 0 <= n <= d == size and
                    all(type(obj[k]) is int and 0 <= obj[k] <= 5 for k in ("OPB","UPB","RII","FM","VG","Judge"))):
                    grades[arm] = n
        except (ValueError, KeyError, TypeError):
            continue
        if set(grades) != {"anchor","rp","empty"}:
            continue
        group = card["stratum"]
        for arm, n in grades.items():
            totals[group][arm] += n
        totals[group]["common"] += 1
        totals[group]["positions"] += size
        for role in set(roles):
            k = roles.count(role)
            row = counts[group + "/" + role]
            row["positions"] += k
            for arm, n in grades.items():
                row[arm + "_min"] += max(0, n - (size - k))
                row[arm + "_max"] += min(k, n)
    settled = load(trial / "private/SETTLED.json")["groups"]
    for group, row in settled.items():
        assert totals[group] == {key:row[key if key in ("common","positions") else key + "_Match"]
                                 for key in ("common","positions","anchor","rp","empty")}
    return counts


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1])), indent=2, sort_keys=True))
