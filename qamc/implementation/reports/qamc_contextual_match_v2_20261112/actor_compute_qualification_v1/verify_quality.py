"""Compute paired comparison tables from the released grading summaries."""
from collections import Counter
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
FLASH, XHIGH, MAX = "default", "xhigh", "max"


def load(name):
    return json.loads((HERE / name).read_bytes())


def rpe_numbers(row):
    s = row["score"]
    d, f = s.get("DetailedJudge", {}), s.get("Figure14Judge", {})
    m = d.get("match")
    if d.get("status") != "OK" or f.get("status") != "OK" or not m:
        return None
    assert m["positions"] == f["positions"]
    return {
        "detail_match": m["matched"], "positions": m["positions"], "figure14_match": f["matched"],
        "opb": d["OPB"], "upb": d["UPB"], "fm": d["FM"],
    }


def bench_numbers(row):
    score = row["score"]
    if not score:
        return None
    a, n = score["non_bold_aar"]
    return {**{k: v for k, v in score.items() if k != "non_bold_aar"},
            "non_bold_aar_numerator": a, "non_bold_aar_denominator": n}


def compare():
    routes, flash, max_result = [load(p) for p in ("RESULTS.json", "QUALITY.json", "MAX_QUALITY.json")]
    for block in (flash, max_result):
        assert block["actor_calls"] == 0 and block["grade_calls"] == sum(block["statuses"].values())
        assert len(block["rows"]) == 12 and len({(r["uid"], r["arm"]) for r in block["rows"]}) == 12
    b1 = {r["uid"]: r for r in flash["rows"] if r["arm"] == FLASH}
    b2 = {r["uid"]: r for r in max_result["rows"] if r["arm"] == FLASH}
    assert b1 == b2 and len(b1) == 6
    unique = flash["rows"] + [r for r in max_result["rows"] if r["arm"] == MAX]
    by_config = {(r["uid"], r["arm"]): r for r in unique}
    assert set(by_config) == {(r["uid"], r["path"]) for r in routes["rows"]}
    assert all(r["complete"] == by_config[r["uid"], r["path"]]["answer_ready"]
               for r in routes["rows"])
    result = {}
    for name, decode in (("RPEval", rpe_numbers), ("BenchPreS", bench_numbers)):
        ids = {uid for uid, item in b1.items() if item["benchmark"] == name}
        sums = {a: Counter() for a in (FLASH, XHIGH, MAX)}
        for uid in sorted(ids):
            decoded = {a: decode(by_config[uid, a]) for a in sums}
            if any(row is None for row in decoded.values()):
                continue
            for arm, row in decoded.items():
                sums[arm].update(row)
                sums[arm]["common_tasks"] += 1
        result[name] = sums
    result["PersistBench"] = {row["track"]: {a: by_config[uid, a]["score"] for a in (FLASH, XHIGH, MAX)}
                              for uid, row in b1.items() if row["benchmark"] == "PersistBench"}
    result["calls"] = routes["actual"] + flash["grade_calls"] + max_result["grade_calls"]
    result["reported_tokens"] = sum(r["tokens"] for r in (routes, flash, max_result))
    return result


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2, sort_keys=True))
