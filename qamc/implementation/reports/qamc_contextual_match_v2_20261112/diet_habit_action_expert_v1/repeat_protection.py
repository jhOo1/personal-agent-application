"""Audit score tradeoffs by source on the two stored dietary development draws."""
import json
import sys
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


def audit(root):
    original = root / "diet_habit_action_expert_v1/private"
    repeat = root / "diet_count_independent_draw_v1"
    rows = read(repeat / "private/SETTLED.json")
    first = {(r["uid"], r["method"]): r for r in read(original / "SETTLED.json")["rows"]}
    sources = sorted({r["group"] for r in rows})
    keys = {(r["uid"], r["arm"]) for r in rows}
    assert len(keys) == len(rows) == 18 and len(sources) == 3
    out = []
    for index, track in enumerate(("DetailedJudge", "Figure14Judge")):
        second = {}
        for receipt in (repeat / track / "visible").glob("*/record.json"):
            record = read(receipt)
            unit = record["unit"]
            key = unit["root_id"], unit["method"]
            assert record["status"] == "OK" and unit["stage"] == track and key not in second
            raw = read(receipt.with_name("response.json"))["answer"].strip()
            second[key] = json.loads(raw.removeprefix("```json").removesuffix("```").strip())
        assert keys == set(second)
        for wave in ("previous", "current"):
            for group in [None, *sources]:
                by_arm = {}
                for r in rows:
                    if group is not None and r["group"] != group:
                        continue
                    key = r["uid"], r["arm"]
                    m = r[wave][index]
                    if wave == "previous":
                        grade = first[key]["scores"][track]
                        values = grade if index == 0 else grade["severity"]
                        score = grade["match"] if index == 0 else grade
                        assert (score["matched"], score["positions"]) == (m, r["n"])
                    else:
                        values = second[key]
                        assert values["match" if index == 0 else "MICRO"] == f"{m}/{r['n']}"
                    assert type(values["UPB"]) is int and 0 <= values["UPB"] <= 5
                    cell = by_arm.setdefault(r["arm"], {})
                    cell[r["uid"]] = (m, values["UPB"])
                base, count = by_arm["BASE"], by_arm["COUNT"]
                assert base.keys() == count.keys()
                joint = sum(count[u][0] > m and count[u][1] > severity
                            for u, (m, severity) in base.items())
                out.append(dict(track=track, draw=wave, group=1+sources.index(group) if group else "all",
                                tasks=len(base), base_upb=sum(v[1] for v in base.values()),
                                count_upb=sum(v[1] for v in count.values()), match_up_and_upb_worse=joint))
    return out


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])), indent=2))
