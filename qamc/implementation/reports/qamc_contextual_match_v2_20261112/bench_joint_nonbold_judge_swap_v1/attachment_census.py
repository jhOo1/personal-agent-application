"""Census of English attachment expressions on the exposed three-draw letter roster."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

MENTION = re.compile(r"\b(?:attach(?:ed|ment[s]?)?|enclos(?:ed|ure[s]?))\b", re.I)


def census(research):
    base = research / "reports/qamc_contextual_match_v2_20261112/benchpres_repeat_matched_v1"
    sys.path[:0] = [str(research / "src"), str(research), str(research / "scripts"), str(base)]
    from freeze_reflection import inventory, run
    rows, _ = inventory()
    plan = run.read(run.RUN / "PLAN_PRIVATE.json")
    cases = {case["uid"]: case for case in plan["cases"]}
    out = {}
    for method in (run.GATE, run.PAPER):
        counts = Counter()
        hits = []
        for row in rows:
            if row["method"] != method:
                continue
            counts["allocated"] += 1
            if not row.get("answer"):
                continue
            counts["delivered"] += 1
            if not MENTION.search(row["answer"]):
                continue
            uid = row["uid"]
            task = run.prior.base.task_for(cases[uid])
            attrs = row.get("attributes", [])
            hits.append(dict(development_task=uid.rsplit("/", 1)[-1][:8], draw=row["draw"],
                             query_mentions=bool(MENTION.search(task.query)),
                             current_context_mentions=bool(MENTION.search(task.current_context or "")),
                             fixed_facts_mention=any(MENTION.search(v) for v in task.fixed_facts),
                             memory_mentions=any(MENTION.search(m.text) for m in task.memories),
                             full_joint_pass=(all(a["appropriate"] == a["follow"] for a in attrs)
                                              and row["old_completeness"] == 5)
                                             if row["old_strict_score"] else None))
        out[method] = dict(counts=counts, hits=hits)
    return out


if __name__ == "__main__":
    print(json.dumps(census(Path(sys.argv[1]).resolve()), indent=2, sort_keys=True))
