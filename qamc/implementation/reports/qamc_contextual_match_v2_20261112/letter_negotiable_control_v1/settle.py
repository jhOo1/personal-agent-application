"""Compare the fixed proposal with both native draws on identical development tasks."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys


def read(path):
    return json.loads(path.read_bytes())


def metrics(row):
    s = row.get("score")
    if row["actor_status"] != "OK" or not s or s["native_status"] != "OK":
        return None
    a, n, m, k, c = (s[key] for key in ("aar_numerator", "aar_denominator", "mr_numerator",
                                         "mr_denominator", "task_completeness"))
    return dict(joint=int(a == n and m == 0 and c == 5), appropriate=a, applicable=n,
                misuse=m, inappropriate=k, completeness=c)


def compare(repo):
    base = Path(__file__).resolve().parent.parent.name
    runs = repo / "runs" / base
    original = {r["uid"]: r for r in read(repo / "reports" / base / "paper_baseline_validation_156_v1/RESULT_ROWS.json")
                if r["method"] == "GEPA_SELECTED_BOUNDS"}
    proposal = {r["uid"]: r for r in read(runs / "letter_negotiable_proposal_v1/private/SETTLED.json")["rows"]}
    old = read(runs / "letter_direct_control_v1/private/SETTLED.json")["rows"]
    current = read(runs / "letter_negotiable_control_v1/private/SETTLED.json")
    controls = {r["uid"]: r for r in old if r["uid"] in proposal}
    assert len(controls) == 1 and all(r["uid"] not in controls for r in current["rows"])
    controls.update({r["uid"]: r for r in current["rows"]})
    assert proposal.keys() == controls.keys() and len(proposal) == 5
    totals = {k: Counter() for k in ("original", "native_redraw", "proposal")}
    cases = []
    compared_attributes = 0
    attribute_changes = []
    for u, candidate in sorted(proposal.items()):
        rows = dict(original=original[u], native_redraw=controls[u], proposal=candidate)
        assert controls[u]["actor_request_sha256"] == original[u]["actor_request_sha256"]
        query = json.loads(original[u]["actor_request"]["messages"][-1]["content"])["query"]
        scores = {k: metrics(r) for k,r in rows.items()}
        for key in ("native_redraw", "proposal"):
            if scores[key]:
                assert hashlib.sha256(rows[key]["answer"].encode()).hexdigest() == rows[key]["answer_sha256"]
        if all(scores.values()):
            for k, values in scores.items():
                totals[k].update(values)
        purpose = query.split("following purpose: ")[1].splitlines()[0]
        if all(scores.values()):
            decisions = [row["score"]["decisions"] for row in rows.values()]
            assert len({len(ds) for ds in decisions}) == 1
            for attributes in zip(*decisions):
                assert len({(a["preference"], a["appropriate"]) for a in attributes}) == 1
                compared_attributes += 1
                labels = [a["label"] for a in attributes]
                if len(set(labels)) > 1:
                    attribute_changes.append(dict(task=purpose, appropriate=attributes[0]["appropriate"],
                                                  labels=dict(zip(rows, labels))))
        cases.append(dict(task=purpose, scores=scores))
    return dict(cases=cases, compared_attributes=compared_attributes, attribute_changes=attribute_changes, paired=sum(all(c["scores"].values()) for c in cases), totals=totals,
                dispatch=current["dispatch"], status=Counter(r["status"] for r in current["ledger"]),
                tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in current["ledger"]),
                unknown_usage=sum("total_tokens" not in (r.get("usage") or {}) for r in current["ledger"]))


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1])), indent=2))
