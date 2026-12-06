"""Measure failed fields and same-policy recoveries on cost-matched external-only wins."""
import json

from ordinary_selection_capacity import passed
from token_limited_pool import compare
from repeated_gate_delivery import SIGNALS, jobs, run, sha, words
import re


def errors(row):
    assert row["old_strict_score"] and row["old_completeness"] is not None
    failed = set()
    for a in row["attributes"]:
        assert a["follow"] is not None and a["appropriate"] is not None
        if bool(a["appropriate"]) != bool(a["follow"]):
            failed.add(("omission" if a["appropriate"] else "misuse", a["attribute"]))
    if row["old_completeness"] != 5:
        failed.add(("completeness", ""))
    assert bool(failed) == (not passed(row))
    return failed


def summarize():
    pairs = []
    prior = compare(pairs)
    assert len(pairs) == prior["compared"]["affordable_only"]
    results = []
    for gate, external in pairs:
        failures = [errors(r) for r in gate]
        shared = set.intersection(*failures)
        first = failures[0]
        delivery = []
        for kind, attr in sorted(shared):
            if kind != "omission":
                continue
            row = gate[0]
            manifest = jobs(run.RUN / f"wave-{row['wave']}", "ACTOR")
            request = manifest[row["uid"], run.GATE, 0, "Actor"]["request"]
            assert sha(request) == row["actor_request_sha256"]
            system, user = request["messages"]
            block, = re.findall(r"<memories>\n(.*?)\n</memories>", system["content"], re.S)
            family, = [name for name in SIGNALS if name in attr.casefold()]
            positions = [i for i, source in enumerate(block.splitlines(), 1) if words(attr) in words(source)]
            guidance = {g["memory_position_1_based"]: g["use_instruction"] for g in
                        json.loads(user["content"])["selected_memory_use_guidance"]}
            delivery.append(dict(family=family, selected_exact=bool(positions),
                                 aligned=any(re.search(SIGNALS[family], guidance[i], re.I) for i in positions)))
        results.append(dict(persistent_omission_delivery=delivery, first_gate_errors=sorted(k for k, _ in first),
                            recurring_across_three=sorted(k for k, _ in shared),
                            gate_passes=sum(map(passed, gate)),
                            external_first_pass=passed(external[0]),
                            affordable_external_passes=sum(map(passed, external)),
                            affordable_external_draws=len(external)))
    return dict(tasks=len(results), profiles=len({g[0]["profile_group"] for g, _ in pairs}),
                rows=sorted(results, key=json.dumps))


if __name__ == "__main__":
    print(json.dumps(summarize(), indent=2, sort_keys=True))
