"""Replay session-scoped preparation against the later, independent draft draws."""

from collections import Counter
from pathlib import Path
from runpy import run_path
import json

from qamc.common import sha
from session import DraftSession, PREPARATION


BASE = Path(__file__).resolve().parent.parent
archive = run_path(str(BASE / "persist_integrated_expansion_v1/trial.py"))
read = archive["read"]
STUDY = archive["RUN"]
POLICIES = {
    "plan_only": {"ExtensionPlan"},
    "prepare_once": PREPARATION,
    "exploratory_route_only": {"ExtensionRoute"},
    "exploratory_packet_only": {"PacketPreparation"},
    "exploratory_ipe_only": {"IPE"},
    "exploratory_mle_only": {"MLE"},
}


class DifferentRequest(Exception):
    """A newly constructed request has no same-draw receipt."""

    def __init__(self, stage, wire):
        self.stage, self.wire = stage, wire


def index_receipts(service, roots):
    indexed = {}
    for draw in (1, 2, 3):
        for path in STUDY.glob(f"D{draw}Step*/visible/*/record.json"):
            meta = read(path)
            unit = meta["unit"]
            if unit["root_id"] not in roots or unit["method"] != "QAMC":
                continue
            assert meta["reference_config_sha256"] == service
            wire = read(path.with_name("request.json"))
            assert sha(wire) == meta["request_sha256"]
            receipt = {"status": meta["status"], "answer": None}
            if meta["status"] == "OK":
                receipt["answer"] = read(path.with_name("response.json"))["answer"]
            indexed.setdefault((draw, unit["root_id"], meta["request_sha256"]), []).append((wire, receipt))
    return indexed


def recorded_trace(row, indexed):
    used = Counter()
    trace = {}
    for stage, digest in row["trace"]:
        key = row["draw"], row["uid"], digest
        wire, receipt = indexed[key][used[key]]
        used[key] += 1
        if (stage, digest) in trace:
            raise ValueError("Repeated identical requests at the same stage are unsupported")
        trace[stage, digest] = (wire, receipt)
    return trace


def fingerprint(result):
    return result["status"], sha(result["answer"]) if result["status"] == "OK" else None


def replay(trace, generate):
    visited = set()

    def request(stage, wire):
        key = stage, sha(wire)
        if key not in trace or key in visited:
            raise DifferentRequest(stage, wire)
        original, receipt = trace[key]
        assert original == wire
        visited.add(key)
        return dict(receipt)

    try:
        return generate(request), visited, None
    except DifferentRequest as error:
        return None, visited, error


def visible_history(wire):
    try:
        packet = json.loads(wire["messages"][-1]["content"])
        return tuple((source["memory_id"], source["text"]) for source in packet["history"])
    except (KeyError, TypeError, ValueError):
        return None


def main():
    cards, service = archive["enroll"]()
    tasks = archive["load_tasks"](cards)
    result = read(STUDY / "private/SETTLED.json")
    rows = {(row["uid"], row["draw"]): row for row in result["rows"] if row["arm"] == "QAMC"}
    assert len(rows) == 35
    bank = index_receipts(service, cards)
    traces = {key: recorded_trace(row, bank) for key, row in rows.items()}
    generator = archive["generate"]

    for (uid, _), row in rows.items():
        trace = traces[uid, row["draw"]]
        baseline, looked_up, divergence = replay(trace, lambda request: generator(*tasks[uid], request))
        assert divergence is None
        assert looked_up == set(trace)
        assert fingerprint(baseline) == (row["generation"], row["answer"])

    panels = {}
    for label, stages in POLICIES.items():
        counts, changed, evidence = Counter(), Counter(), Counter()
        for uid, card in cards.items():
            session = DraftSession(generator, *tasks[uid], stages=stages)
            for draw in ((1,) if card["category"] == archive["BU"] else (1, 2, 3)):
                row, trace = rows[uid, draw], traces[uid, draw]
                tested, looked_up, divergence = replay(trace, session.draft)
                if draw == 1:
                    assert divergence is None
                    assert fingerprint(tested) == (row["generation"], row["answer"])
                    assert looked_up == set(trace)
                    continue
                counts["assigned_later_draws"] += 1
                counts["original_calls"] += len(trace)
                original_preparation = sum(stage in PREPARATION for stage, _ in trace)
                counts["original_preparation_calls"] += original_preparation
                if tested is None or fingerprint(tested) != (row["generation"], row["answer"]):
                    counts["unmatched"] += 1
                    changed[divergence.stage if divergence else "delivery_changed"] += 1
                    if divergence and divergence.stage == "Writer":
                        original = [wire for (stage, _), (wire, _) in trace.items() if stage == "Writer"]
                        assert len(original) <= 1
                        old = visible_history(original[0]) if original else None
                        new = visible_history(divergence.wire)
                        verdict = ("unavailable" if None in (old, new)
                                   else "different" if old != new else "same")
                        evidence[verdict] += 1
                        counts["known_preparation_avoided"] += original_preparation - len(looked_up)
                    continue
                counts["matched_answers" if tested["status"] == "OK" else "matched_failures"] += 1
                counts["original_calls_on_matches"] += len(trace)
                counts["replay_calls_on_matches"] += len(looked_up)
                counts["avoided_calls_on_matches"] += len(trace) - len(looked_up)
                counts["known_preparation_avoided"] += len(trace) - len(looked_up)
        panels[label] = dict(counts, first_divergence=changed,
                             verbatim_history_on_diverged_writers=evidence)
    print(json.dumps(dict(archived_deployments=len(rows), archived_calls=sum(len(r["trace"]) for r in rows.values()),
                          new_requests=0, policies=panels), indent=2))


if __name__ == "__main__":
    main()
