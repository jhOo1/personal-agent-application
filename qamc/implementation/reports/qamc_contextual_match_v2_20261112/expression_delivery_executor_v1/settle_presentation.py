"""Summarize the presentation experiment without issuing requests."""
from collections import Counter
import json
from runpy import run_path

from qamc.common import sha
from presentation_trial import ALIAS, ARMS, HERE, PRIVATE, SOURCE, TRANSFER, read


METRICS = run_path(str(HERE.parent / "shared_task_expert_v1/summarize.py"))
STRONG = "STRONG_GATE"
REFERENCE = ("GENERAL_ONE", "INDEPENDENT_K", STRONG)


def settle():
    frozen, data = (read(PRIVATE / f"{name}.json") for name in ("FROZEN", "SETTLED"))
    original = read(SOURCE / "private/SETTLED.json")
    _, _, transfer_references = TRANSFER.context("BenchPreS")
    kept = frozen["cards"]
    archived = {(r["uid"], r["method"]): r["score"] for r in original["rows"] if r["uid"] in kept}
    archived.update({(r["uid"], STRONG): r["score"] for r in transfer_references
                     if r["uid"] in kept and r["method"] == "GEPA_SELECTED_BOUNDS"})
    rows = {(r["uid"], r["method"]): r for r in data["rows"]}
    presentations = {(uid, arm): wire for uid, arm, wire in read(PRIVATE / "PRESENTATION_WIRES.json")}
    if set(rows) != {(uid, arm) for uid in kept for arm in ARMS}:
        raise ValueError("The output panel does not match the frozen assignment")
    for uid in kept:
        free, poe = (rows[uid, arm] for arm in ARMS)
        if free["content_request_sha256"] != poe["content_request_sha256"]:
            raise ValueError("The two methods received different shared drafts")
        if (uid, "FREE") in presentations:
            first, second = (presentations[uid, arm] for arm in ARMS)
            if (first["messages"][-1] != second["messages"][-1]
                    or {k: v for k, v in first.items() if k != "messages"}
                    != {k: v for k, v in second.items() if k != "messages"}):
                raise ValueError("Final-call inputs or model settings diverged")
        for arm, row in (("FREE", free), ("POE", poe)):
            if row["actor_status"] == "OK" and (row["answer_sha256"] != sha(row["answer"])
                    or row["actor_request_sha256"] != sha(presentations[uid, arm])):
                raise ValueError("Output hash mismatch")
    grades = {**archived, **{key: row.get("score") for key, row in rows.items()}}
    metrics = {key: METRICS["metrics"]({"benchmark": "BenchPreS", "score": value})
               for key, value in grades.items()}
    comparisons = {}
    for arms in (ARMS, (*REFERENCE, *ARMS), *((a, b) for a in ARMS for b in REFERENCE)):
        valid, outcomes, totals = [], Counter(), {a: Counter() for a in arms}
        for uid in kept:
            paired = [metrics.get((uid, a)) for a in arms]
            if not all(paired):
                continue
            METRICS["check_denominators"](paired)
            valid.append(uid)
            for a, value in zip(arms, paired, strict=True):
                totals[a].update(value)
            if len(arms) == 2:
                d = paired[0]["primary"] - paired[1]["primary"]
                outcomes["win" if d > 0 else "loss" if d < 0 else "tie"] += 1
        comparisons["_vs_".join(arms)] = {"paired": len(valid), "assigned": len(kept),
                                         "totals": totals, "primary_outcomes": outcomes}
    operations = Counter()
    for (uid, arm), row in rows.items():
        if arm == "POE" and "operation" in row:
            operation = row["operation"]
            operations[operation["status"]] += 1
            operations["emphasis"] += int(operation["emphasis"])
            operations["signature"] += int(operation["signature"])
    by_stage = {}
    for record in data["ledger"]:
        stage = record["unit"]["stage"]
        cost = by_stage.setdefault(stage, Counter())
        cost[record["status"]] += 1
        usage = (record.get("usage") or {}).get("total_tokens")
        cost["tokens"] += usage or 0
        cost["usage_unknown"] += int(usage is None)
        cost["retries"] += record.get("automatic_retries", 0)
        if record["status"] == "OK" and record.get("returned_models") != [ALIAS]:
            raise ValueError("Returned model differs from the requested alias")
    return {"comparisons": comparisons, "operations": operations, "ledger_by_stage": by_stage,
            "dispatch": data["dispatch"]}


if __name__ == "__main__":
    print(json.dumps(settle(), indent=2, sort_keys=True))
