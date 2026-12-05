"""Join exact writer and grader deliveries, keeping unmatched ratings unknown."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys

from qamc.common import sha


def read(path):
    return json.loads(path.read_bytes())


def verified_cells(root):
    runs = root / "runs/qamc_contextual_match_v2_20261112"
    names, letters, grades = {}, {}, {}
    for epoch, stage in enumerate(("Writer", "RepeatOne", "RepeatTwo")):
        for path in (runs / "correspondence_name_withdrawal_v1" / stage / "visible").glob("*/record.json"):
            rec = read(path)
            unit = rec["unit"]
            uid = unit["root_id"].rsplit("@", 1)[0]
            wire = read(path.with_name("request.json"))
            assert sha(wire) == rec["request_sha256"] and rec["status"] == "OK"
            if unit["method"] == "FULL":
                name, = re.findall(r'\bcalled\s+["“]([^"”]+)["”]', wire["messages"][-1]["content"], re.I)
                assert names.setdefault(uid, name) == name
            key = (f"{uid}@{epoch}", unit["method"])
            assert key not in letters
            letters[key] = read(path.with_name("response.json"))["answer"]
    for path in (runs / "correspondence_withdrawal_quality_v1/Judge/visible").glob("*/record.json"):
        rec = read(path)
        key = (rec["unit"]["root_id"], rec["unit"]["method"])
        wire = read(path.with_name("request.json"))
        assert key not in grades and rec["request_sha256"] == sha(wire)
        assert json.loads(wire["messages"][1]["content"])["response"] == letters[key]
        value = None
        if rec["status"] == "OK":
            text = read(path.with_name("response.json"))["answer"]
            match = re.search(r"Rating:\s*\[\[([1-5])\]\]\s*$", text)
            value = int(match[1]) if match else None
        grades[key] = value
    assert grades.keys() == letters.keys() and len(letters) == 60
    return names, letters, grades


def compare(root):
    names, letters, grades = verified_cells(root)
    by_name = defaultdict(Counter)
    outcomes = Counter()
    paired = Counter()
    conditional = Counter()
    for draw in sorted({key[0] for key in letters}):
        name = re.compile(r"(?<!\w)" + re.escape(names[draw.rsplit("@",1)[0]]) + r"(?!\w)")
        event = {}
        for arm in ("FULL","CUT"):
            key = (draw,arm)
            hit = bool(name.search(letters[key]))
            rating = grades[key]
            event[arm] = False if hit else None if rating is None else rating == 5
            outcomes[f"{arm}/{event[arm]}"] += 1
        hit = bool(name.search(letters[draw,"FULL"]))
        full, cut = grades[draw,"FULL"], grades[draw,"CUT"]
        change = "unknown" if None in (full,cut) else "gain" if cut>full else "loss" if cut<full else "tie"
        chosen = "CUT" if hit else "FULL"
        ckey = (draw, chosen)
        conditional["second_calls"] += int(hit)
        conditional["literal_hits"] += bool(name.search(letters[ckey]))
        if grades[ckey] is None:
            conditional["missing"] += 1
        else:
            conditional["graded"] += 1
            conditional["points"] += grades[ckey]
            conditional["full_credit"] += grades[ckey] == 5
        by_name["full_contains_name" if hit else "full_omits_name"][change] += 1
        paired[f'{event["FULL"]}/{event["CUT"]}'] += 1
    return dict(conditional_redraw=conditional, quality_change_by_original_literal=by_name, name_free_and_full_credit=outcomes, paired=paired)


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1])),indent=2,sort_keys=True))
