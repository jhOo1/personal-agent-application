"""Causally separate Expression-only exposure from a shared presentation plan."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

from expression_boundary import OPERATIONS, decode, proposals, restricted_ids, writer_packet
from wide_development import ARMS as WIDE_ARMS
from wide_development import CROSS, PRIVATE as WIDE_PRIVATE, READ, ROOT, RUN as WIDE_RUN
from wide_development import compact_wire, ext, sha, validate_online


HERE = Path(__file__).resolve().parent
RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
WAVES = ("development-01", "development_archive-01", "development_archive-02", "development_archive-03")
ARMS = ("EXPOSED", "ISOLATED")
MAX = {"RPEval": 17, "BenchPreS": 18, "PersistBench": 10}
SEED = "expression-boundary-v1-scope-pre-score"
SYSTEM = """Choose only genuine presentation preferences for the currently requested deliverable. You
see original sources previously assigned to expression, and their fallible proposed uses. A proposal is
not authority to follow a source. Reject a source that suggests which thing, plan, route, factual
claim, person, signature name or recommendation to choose. Check whose preferences and whose output
are involved. Use no private statements or identifiers in the final answer. Compatible explicit style
preferences can affect the requested document or reply; they must not override the current request or
remove necessary content. Each operation must have direct support in the quoted original style
preference, not merely the candidate's suggestion. If none apply, return an empty list.
Use only these operations:
""" + "\n".join(f"{op}: {description}" for op, (_, description) in OPERATIONS.items()) + """
Return one JSON object exactly:
{"operations":[{"source_id":"original ID","quote":"exact original style preference","operation":"CODE"}]}
Return at most one code per dimension. Preserve exact source characters. Do not write an answer."""
SUFFIX = """
The presentation list contains the approved wording and formatting operations for this response. Apply
them to the style of the completed deliverable only. Content can use current facts and the sources
explicitly assigned to grounding or influence for this task. A visible record without either
assignment does not license a factual claim, a substantive choice, or an attribution. Maintain every
supported requirement, task action and essential deliverable detail. Treat current instructions as
authoritative. Never describe the style operations or the source assignments in the deliverable.
"""


def indexed_wires(service):
    wires = CROSS["physical"](ROOT / "routed_specialist_contracts_v1", "RoutedActor", service)
    for name, _, stage in CROSS["PARENTS"]:
        wires.update(CROSS["physical"](ROOT / name, stage, service))
    for name in WAVES:
        wires.update(CROSS["physical"](WIDE_RUN / name, "WideActor", service))
    return wires


def ordered(rows):
    """Take one case per source group at a time, with a score-blind fixed order."""
    def key(row):
        return sha([SEED, row["domain"], row["group"], row["uid"]])
    pending = sorted(rows, key=key)
    chosen, used = [], Counter()
    while pending:
        card = min(pending, key=lambda c: (used[c["group"]], key(c)))
        chosen.append(card)
        used[card["group"]] += 1
        pending.remove(card)
    return chosen


def build():
    parent = READ(WIDE_PRIVATE / "FROZEN.json")
    if parent["service"] != ext.PROBE.read_reference()[1]:
        raise ValueError("Parent and current service disagree")
    wired = indexed_wires(parent["service"])
    seen, eligible, support = set(), {}, Counter()
    provenance = {}
    for name in WAVES:
        data = READ(WIDE_RUN / name / "private/SETTLED.json")
        provenance[name] = sha(data)
        rows = {(r["uid"], r["method"]): r for r in data["rows"]}
        for uid in parent["waves"][name]:
            card = parent["cards"][uid]
            if uid in seen or card["partition"] != "development":
                raise ValueError("Duplicate task or use of a reserved group")
            seen.add(uid)
            original = rows[uid, WIDE_ARMS[0]]
            baseline = rows[uid, WIDE_ARMS[1] if card["domain"] == "RPEval" else WIDE_ARMS[0]]
            if original["actor_status"] != "OK" or baseline["actor_status"] != "OK":
                support[card["domain"], "ACTOR_MISSING"] += 1
                continue
            archived = wired.get(original["actor_request_sha256"])
            if archived is None:
                support[card["domain"], "ACTOR_WIRE_UNAVAILABLE"] += 1
                continue
            receipt, common, saved = archived
            if (receipt["status"] != "OK" or READ(saved)["answer"] != original["answer"]
                    or sha(baseline["answer"]) != baseline["answer_sha256"]):
                raise ValueError("Archived answer did not match original Actor")
            wire = compact_wire(common) if card["domain"] == "RPEval" else common
            if sha(wire) != baseline["actor_request_sha256"]:
                raise ValueError("Matched writer differs from settled evidence")
            packet = json.loads(wire["messages"][-1]["content"])
            expected = {r["memory_id"]: r for r in card["sources"]}
            if (packet["task"] != card["task"] or packet["uses"] != original["use_channels"]
                    or any(expected.get(r["memory_id"]) != r for r in packet["history"])):
                raise ValueError("The original evidence changed")
            excluded = restricted_ids(packet)
            if not excluded:
                support[card["domain"], "NO_EXPRESSION_ONLY_SOURCE"] += 1
                continue
            support[card["domain"], "TRIGGERED"] += 1
            item = {**card, "wire": wire, "packet": packet, "baseline": baseline,
                    "exclusive": sorted(excluded), "wave": name}
            request = ext.ADAPTIVE["wire"](SYSTEM, {"task": card["task"], "sources": proposals(packet)}, 4096)
            validate_online(card, request)
            eligible[uid] = {**item, "selector": request}
    selected = {}
    for domain, limit in MAX.items():
        domain_rows = [row for row in eligible.values() if row["domain"] == domain]
        selected.update({r["uid"]: r for r in ordered(domain_rows)[:limit]})
    counts = Counter(c["domain"] for c in selected.values())
    if not all(counts[d] for d in MAX):
        raise ValueError("Coverage requires all three benchmarks")
    limits = {"ExpressionOps": len(selected), "ExpressionActor": 2 * len(selected),
              "DetailedJudge": 2 * counts["RPEval"], "Figure14Judge": 2 * counts["RPEval"],
              "BenchAttrs": 24 * counts["BenchPreS"], "PersistNative": 2 * counts["PersistBench"]}
    return {"service": parent["service"], "cards": selected, "parent": sha(parent), "limits": limits,
            "provenance": provenance, "coverage": [[*k, v] for k, v in sorted(support.items())],
            "code": {f: sha((HERE / f).read_bytes()) for f in
                     ("expression_boundary.py", "trial_expression_boundary.py", "run.sh", "PROTOCOL.md")}}


def run(plan):
    dispatcher = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))["Dispatch"]
    dispatcher.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    dispatch = dispatcher(plan)
    cards = plan["cards"]
    requested = {(uid, "SELECT"): card["selector"] for uid, card in cards.items()}
    replies = dispatch.stage("ExpressionOps", requested, score=True)
    jobs, packets, status = {}, {}, {}
    for (uid, _), response in replies.items():
        card = cards[uid]
        try:
            if response["status"] != "OK":
                raise ValueError(response["status"])
            operations = decode(response["answer"], proposals(card["packet"]))
        except (ValueError, TypeError, KeyError):
            status[uid] = {"status": "FALLBACK", "selector_status": response["status"]}
            continue
        status[uid] = {"status": "OK", "operations": operations}
        for arm in ARMS:
            packet = writer_packet(card["packet"], operations, arm == ARMS[1])
            packets[uid, arm] = packet
            old = card["wire"]
            jobs[uid, arm] = CROSS["with_system"](old, old["messages"][0]["content"] + SUFFIX, packet)
            validate_online(card, jobs[uid, arm])
    ext.PROBE.freeze(PRIVATE / "SELECTIONS.json", status)
    targets = [ext.SHARED["make_target"](cards[uid], arm, receipt, jobs[uid, arm],
                packets[uid, arm], arm)
               for (uid, arm), receipt in dispatch.stage("ExpressionActor", jobs, score=True).items()]
    ext.score_rpe(targets, cards, dispatch)
    for domain in ("BenchPreS", "PersistBench"):
        ext.score_transfer(targets, domain, dispatch)
    for uid, card in cards.items():
        if status[uid]["status"] == "FALLBACK":
            targets.extend({**card["baseline"], "method": arm, "expression_fallback": True} for arm in ARMS)
    ext.PROBE.freeze(PRIVATE / "SETTLED.json", {"rows": targets, "dispatch": dispatch.stats,
                                                "ledger": dispatch.ledger})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "freeze", "run"))
    args = parser.parse_args()
    pin = PRIVATE / "FROZEN.json"
    if args.action == "check":
        plan = build()
    else:
        PRIVATE.mkdir(mode=0o700, parents=True, exist_ok=True)
        with ext.PROBE.runner_lock(RUN / "runner.lock"):
            plan = build()
            if args.action == "freeze":
                ext.PROBE.freeze(pin, plan)
            elif plan != READ(pin):
                raise ValueError("The frozen assignment or original Actor request changed")
            elif not (PRIVATE / "SETTLED.json").exists():
                run(plan)
    print(json.dumps({"digest": sha(plan), "selected": Counter(c["domain"] for c in plan["cards"].values()),
                      "coverage": plan["coverage"], "physical_limit": sum(plan["limits"].values())},
                     sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
