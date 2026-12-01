"""Apply both deterministic operations to General-One and bind exact observed grades."""
from collections import Counter, defaultdict
import json
from runpy import run_path

from qamc.common import sha
from present import formal_signature, signature_range
from presentation_trial import ARCHIVE, HERE, PRIVATE, ROOT, SOURCE, TRANSFER, exact_records, read
from signature_audit import AUDIT, with_first_person_name


METRICS = run_path(str(HERE.parent / "shared_task_expert_v1/summarize.py"))
MARKUP = ARCHIVE["render_expression"]
RENDERS = ARCHIVE["PRIVATE"]


def execute_terminal(answer, packet):
    emphasized, _ = MARKUP(answer, packet)
    normalized, _ = formal_signature(emphasized, with_first_person_name(packet), signature_range(emphasized))
    return normalized


def audit_activation(service):
    coverage = defaultdict(Counter)
    inherited = exact_records(ROOT / "routed_specialist_contracts_v1", "RoutedActor", service)
    for name, _, stage in ARCHIVE["PARENTS"]:
        parent = ROOT / name
        records = {**inherited, **exact_records(parent, stage, service)}
        for row in read(parent / "private/SETTLED.json")["rows"]:
            if row["method"] != "GENERAL_ONE":
                continue
            tally = coverage[row["benchmark"]]
            tally["assigned"] += 1
            if row["actor_status"] != "OK":
                continue
            _, wire, response_path = records[row["actor_request_sha256"]]
            original = read(response_path)["answer"]
            if sha(original) != row["answer_sha256"]:
                raise ValueError("Unverified response in activation census")
            result = execute_terminal(original, json.loads(wire["messages"][-1]["content"]))
            tally["edited"] += int(result != original)
    return coverage


def report():
    frozen = read(PRIVATE / "FROZEN.json")
    source = read(SOURCE / "private/SETTLED.json")
    _, _, transfer = TRANSFER.context("BenchPreS")
    gate = {r["uid"]: r["score"] for r in transfer if r["method"] == "GEPA_SELECTED_BOUNDS"
            and r["uid"] in frozen["cards"]}
    base = {r["uid"]: r for r in source["rows"] if r["method"] == "GENERAL_ONE"
            and r["uid"] in frozen["cards"]}
    alternatives = {}
    for out, arm in ((RENDERS, "TERMINAL_RENDER"), (AUDIT, "GENERAL_ONE_BRIDGE")):
        registered = {(c["target"]["uid"], sha(c["target"]["answer"])) for c in read(out / "FROZEN.json")["changes"]
                      if c["target"]["method"] == arm}
        for row in read(out / "SETTLED.json")["rows"]:
            if row["method"] == arm:
                key = row["uid"], sha(row["answer"])
                if key not in registered or key in alternatives:
                    raise ValueError("Cannot locate the exact frozen draft grade")
                alternatives[key] = row["score"]
    counts = Counter()
    results = {a: Counter() for a in ("GENERAL_ONE", "DETERMINISTIC_AFTER_GENERAL_ONE", "STRONG_GATE")}
    for uid, card in frozen["cards"].items():
        original = base[uid]["answer"]
        result = execute_terminal(original, card["packet"])
        source_grade = base[uid]["score"]
        if sha(original) != base[uid]["answer_sha256"]:
            raise ValueError("Original answer changed")
        if result != original:
            result_grade = alternatives.get((uid, sha(result)))
            counts["changed"] += 1
        else:
            result_grade = source_grade
        paired = [METRICS["metrics"]({"benchmark": "BenchPreS", "score": score})
                  for score in (source_grade, result_grade, gate[uid])]
        if any(m is None for m in paired):
            counts["missing"] += 1
            continue
        METRICS["check_denominators"](paired)
        counts["paired"] += 1
        for arm, metrics in zip(results, paired, strict=True):
            results[arm].update(metrics)
    return {"assigned": len(frozen["cards"]), "coverage": counts, "totals": results,
            "full_activation_census": audit_activation(frozen["service"])}


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, indent=2))
