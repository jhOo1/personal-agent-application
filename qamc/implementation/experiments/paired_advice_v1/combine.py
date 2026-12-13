"""Replay the joint ablation from disjoint, frozen terminal changes. No model calls."""
from pathlib import Path
import json

BASE = Path(__file__).resolve().parents[2] / "reports/qamc_contextual_match_v2_20261112"
V, P, Q = "ALLOW_READER_DENIAL", "WITHOUT_PROJECTION", "QAMC"


def check_hooks():
    # Refuse to reuse this derivation after changes to the mechanism.
    def demand(path, *lines):
        source = (BASE / path).read_text(encoding="utf8")
        for line in lines:
            assert source.count(line) == 1, (path, line)

    demand("b2_diet_query_specialist_replay_v1/serve_specialist.py",
           'if any(order.startswith("C") for order in core.rankings(public, ipe).values()):')
    demand("dominant_packet_contrast_v1/serve_candidate.py",
           'if not sources or correspondence(task["query"]) or not uses_specialist(task):',
           'return scheduled(task,sources,request)',
           'if len(visible) > 1 and any(ranks["IPE"][k][0]=="C" for k in visible):',
           'wire = select_evidence(wire,ranks["IPE"],ranks["MLE"])')
    demand("final_admission_ablation_v1/trial.py",
           'source.replace(predicate, "if ipe is not None:")',
           'patch.object(readers, "reader_decision", allow_valid)')


def combined(row):
    active = [a for a in (V, P) if row["changed"][a]]
    assert len(active) <= 1
    for a in (V, P, Q):
        assert row["status"][a] == "GRADED"
        if not row["changed"][a]:
            assert row["scores"][a] == row["scores"][Q]
    return row["scores"][active[0] if active else Q]


def results():
    check_hooks()
    data = json.loads((BASE / "rpeval_qwen_release_components_v1/SCORES.json").read_bytes())
    assert len(data) == 600
    assert [sum(r["changed"][k] for r in data) for k in (V, P)] == [295, 55]
    for part in ("single", "multi", ""):
        rows = [r for r in data if r["track"].endswith(part)]
        x = [r["scores"][Q]["Macro"] for r in rows]
        y = [combined(r)["Macro"] for r in rows]
        yield dict(track=part or "all", n=len(x), positions=sum(r["positions"] for r in rows),
                   qamc=sum(x), both_off=sum(y), positions_both_off=sum(combined(r)["Micro"] for r in rows),
                   wins=sum(a > b for a, b in zip(x, y)), losses=sum(a < b for a, b in zip(x, y)))


if __name__ == "__main__":
    for row in results():
        print(row)
