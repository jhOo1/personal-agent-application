"""Pool disjoint selector-failure comparisons without selecting answers by score."""
from collections import Counter
import argparse
import json
from pathlib import Path


def summarize(root):
    metrics = ("aar_numerator", "aar_denominator", "mr_numerator", "mr_denominator", "task_completeness")
    totals = {"candidate": Counter(), "control": Counter()}
    costs = Counter()
    writer_usage = {"candidate": Counter(), "control": Counter()}
    cases = []
    prior_ids = set()
    for dirname, method in (("bench_verified_echo_v1", "VERIFIED_ECHO"),
                            ("bench_explicit_only_v1", "EXPLICIT_ONLY")):
        area = root / dirname
        rows = json.loads((area / "RESULTS.json").read_bytes())
        ids = {r["uid"] for r in rows}
        assert not (ids & prior_ids)
        prior_ids.update(ids)
        records = [json.loads(f.read_bytes()) for f in area.glob("*/execution/visible/*/record.json")]
        for r in records:
            role = "writer" if r["unit"]["stage"] == "Actor" else "judge"
            if role == "writer":
                kind = "candidate" if r["unit"]["method"] == method else "control"
                assert kind == "candidate" or r["unit"]["method"] == "FRESH_SELECTIVITY"
                writer_usage[kind]["calls"] += 1
                for field in ("prompt_tokens", "completion_tokens", "total_tokens"):
                    if field in (r.get("usage") or {}):
                        writer_usage[kind][field] += r["usage"][field]
                    else:
                        writer_usage[kind]["unknown_" + field] += 1
            costs[role + "_calls"] += 1
            costs[role + "_unknown_usage"] += "total_tokens" not in (r.get("usage") or {})
            costs[role + "_tokens"] += (r.get("usage") or {}).get("total_tokens", 0)
        for uid in sorted(ids):
            case = {"policy": method, "root_suffix":uid[-6:]}
            for arm, label in ((method, "candidate"), ("FRESH_SELECTIVITY", "control")):
                subset = [r for r in rows if r["uid"] == uid and r["method"] == arm]
                assert sorted(r["replicate"] for r in subset) == [0,1,2]
                scores = [r["score"] for r in subset if r["score"] is not None]
                outcome = {"allocated":3, "delivered":sum(r["actor_status"] == "OK" for r in subset),
                           "graded":len(scores), **{m:sum(s[m] for s in scores) for m in metrics}}
                case[label] = outcome
                totals[label].update(outcome)
            cases.append(case)
    assert len(prior_ids) == 3
    return {"cases":cases,"totals":totals,"costs":costs,"writer_usage":writer_usage}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("private_run_root", type=Path)
    print(json.dumps(summarize(p.parse_args().private_run_root), indent=2))
