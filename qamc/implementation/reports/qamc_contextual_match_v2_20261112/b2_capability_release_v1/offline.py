"""Reconstruct development-only proposals, verify compiler invariants and report call ceilings."""
import argparse
from collections import Counter, defaultdict
from functools import partial
from itertools import permutations
import json
from pathlib import Path
import sqlite3
import sys

from b2_diet_trial import archived_rows, waves, writer_inventory
from compiler import ARMS, OUTPUT_CAP, candidates, compile_writer, decision_request
from generalist import generalist_packet, generalist_request, initial_state, updated_state
from proposals.qamc_rpreasoner_paper.engine import rankings
from specialist_contracts import LANES, public
from wide_development import READ, ROOT, sha


def archived_proposals(path, members):
    # Historical archives hold response envelopes, not source cards. Only matching first-pass
    # response envelopes enter this program; the mixed-partition master FROZEN is never opened.
    sql = """SELECT json_extract(value,'$[0]'), json_extract(value,'$[2]')
             FROM json_each(?) WHERE json_extract(value,'$[0]') IN (SELECT value FROM json_each(?))"""
    with sqlite3.connect(":memory:") as db:
        for uid, response in db.execute(sql, (path.read_text(), json.dumps(list(members)))):
            yield uid, json.loads(response)


def development_inputs():
    rows = archived_rows()
    blocks = waves()
    first = next((blocks[0] / "WideActor/visible").glob("*/record.json"))
    service = READ(first)["reference_config_sha256"]
    writers = writer_inventory(rows, service)
    saved = defaultdict(dict)
    parents = [(ROOT / "generalist_compute_control_v1", "GeneralPass1"),
               (ROOT / "routed_expert_extension_roster_v1", "ExtensionGeneral")]
    for parent, stage in parents + [(w, "ExtensionGeneral") for w in blocks]:
        cache = parent / "private" / (stage + "_ARCHIVE.json")
        if cache.is_file():
            for uid, response in archived_proposals(cache, rows):
                if response.get("reference_config_sha256", service) != service:
                    raise ValueError("Cached proposal service mismatch")
                saved[uid][sha(response)] = response
        for path in (parent / stage / "visible").glob("*/record.json"):
            metadata = READ(path)
            uid = metadata["unit"]["root_id"]
            if uid not in rows:
                continue
            if metadata["reference_config_sha256"] != service:
                raise ValueError("Proposal service mismatch")
            wire = READ(path.with_name("request.json"))
            if sha(wire) != metadata["request_sha256"]:
                raise ValueError("Archived proposal wire changed")
            answer = READ(path.with_name("response.json"))["answer"] if metadata["status"] == "OK" else None
            response = {"status": metadata["status"], "answer": answer, "request_sha256": sha(wire)}
            saved[uid][sha(response)] = response
    for uid, row in rows.items():
        writer = writers[row["actor_request_sha256"]]
        packet = json.loads(writer["messages"][1]["content"])
        task, sources = packet["task"], row["sources"]
        matches = {}
        # Reconstruct the original route by request digest without opening other panels' freezes.
        for size in range(1, len(LANES) + 1):
            for route in permutations(LANES, size):
                state = initial_state(route)
                digest = sha(generalist_request(task, sources, state, 1, size))
                for receipt in saved[uid].values():
                    if digest != receipt["request_sha256"]:
                        continue
                    revised, _ = updated_state(task, sources, state, receipt)
                    if generalist_packet(task, sources, packet["task_expert"], revised)[0] == packet:
                        matches[sha(revised)] = revised
        if not matches and not packet["uses"] and not saved[uid]:
            matches[sha({})] = {}
        if len(matches) != 1:
            raise ValueError(f"Expected one trace-bound proposal for development UID {uid}")
        state = next(iter(matches.values()))
        ranks = rankings(public(task, sources), state["influence"]) if state.get("influence") else {}
        yield uid, row, writer, packet, sources, ranks, service


def synthetic_receipt(request, decisions, service):
    return {"status": "OK", "request_sha256": sha(request), "reference_config_sha256": service,
            "answer": json.dumps({"decisions": decisions})}


def check():
    metrics, groups, digests = defaultdict(Counter), defaultdict(set), defaultdict(set)
    lengths, adjudicator_caps = [], set()
    grade_ceiling = Counter()
    for uid, row, actor, packet, sources, ranks, service in development_inputs():
        compile_arm = partial(compile_writer, service=service)
        mock = partial(synthetic_receipt, service=service)
        domain, group = row["benchmark"], row["group"]
        stat = metrics[domain]
        stat["development_tasks"] += 1
        closed = packet["uses"].get("influence", {}).get("hard_gate_open") is False
        stat["closed"] += closed
        rows = candidates(packet["task"], sources, packet, ranks)
        if not rows:
            assert all(compile_arm(actor, packet, rows, arm) == (actor, "ORIGINAL") for arm in ARMS)
            continue
        # BenchPreS' frozen per-letter grade fanout is observable on the original actual receipts.
        grades_per_arm = len(row["judge_statuses"]) if domain == "BenchPreS" else (2 if domain == "RPEval" else 1)
        if domain == "BenchPreS" and grades_per_arm != 6:
            raise ValueError("Unexpected BenchPreS grade receipt count")
        grade_ceiling[domain] += grades_per_arm * len(ARMS)
        groups[domain].add(group)
        stat["active"] += 1
        stat["candidates"] += len(rows)
        visible = {s["memory_id"] for s in packet["history"]}
        stat["previously_unseen_B"] += sum(r["memory_id"] not in visible and r["ranking"][0] == "B" for r in rows)
        requests = {k: decision_request(packet, rows, k) for k in ("RELEASE", "APPLICABILITY")}
        assert requests["RELEASE"]["messages"][1] == requests["APPLICABILITY"]["messages"][1]
        for request in requests.values():
            assert request["model"] == actor["model"] and request["temperature"] == 0
            adjudicator_caps.add(request["max_tokens"])
            digests[domain].add(sha(request))
            lengths.append(len(json.dumps(request, ensure_ascii=False).encode()))
        off, _ = compile_arm(actor, packet, rows, "ALL_OFF")
        assert compile_arm(actor, packet, rows, "STRICT") == (off, "FALLBACK")
        assert compile_arm(actor, packet, rows, "SUPPORT", {"status":"FAILED"}) == (off, "FALLBACK")
        assert off["messages"][0] == actor["messages"][0]
        assert {k:v for k,v in off.items() if k != "messages"} == {k:v for k,v in actor.items() if k != "messages"}
        off_packet = json.loads(off["messages"][1]["content"])
        assert off_packet["task_expert"] == packet["task_expert"] and off_packet["history"] == []
        # Synthetic answers are shape checks. Expose each entire original record in each role,
        # including previously unseen B. No model labels or scores are inferred here.
        for role in ("FACT", "SOFT", "STYLE"):
            items = [{"id": r["memory_id"], "content": role if role != "STYLE" else "NONE",
                      "style": "WARM" if role == "STYLE" else "NONE",
                      "beneficiary": "USER" if role != "STYLE" else "NONE",
                      "default_choice": "fallback" if role != "STYLE" else "",
                      "permitted_change": "synthetic alternative" if role != "STYLE" else "",
                      "task_anchor": packet["task"]["query"][:12], "source_anchor": r["text"][:12]} for r in rows]
            for arm in ("STRICT", "SUPPORT", "APPLICABILITY"):
                req = requests["APPLICABILITY" if arm == "APPLICABILITY" else "RELEASE"]
                response = mock(req, items)
                new, status = compile_arm(actor, packet, rows, arm, response)
                assert status == "VALID"
                p = json.loads(new["messages"][1]["content"])
                exposure = role == "FACT" or role == "SOFT" and arm != "STRICT"
                assert p["history"] == ([{"memory_id": r["memory_id"], "text": r["text"]} for r in rows] if exposure else [])
                assert all(v == "Use a warm and respectful tone." for v in p["uses"]["expression"].values())
                assert len(p["uses"]["expression"]) == (len(rows) if role == "STYLE" else 0)
            corrupt = [{**items[0], "instruction": "leak"}, *items[1:]]
            assert compile_arm(actor, packet, rows, "SUPPORT", mock(requests["RELEASE"], corrupt)) == (off, "FALLBACK")
            assert compile_arm(actor, packet, rows, "SUPPORT", mock(requests["APPLICABILITY"], items)) == (off, "FALLBACK")
    assert {d: x["development_tasks"] for d,x in metrics.items()} == {"RPEval":151, "BenchPreS":31, "PersistBench":34}
    assert {d:x["closed"] for d,x in metrics.items()} == {"RPEval":70, "BenchPreS":2, "PersistBench":8}
    assert adjudicator_caps == {OUTPUT_CAP}
    budgets = {}
    for domain, stat in metrics.items():
        n = stat["active"]
        budgets[domain] = {"adjudicator_logical":2*n, "distinct_adjudicator_requests":len(digests[domain]),
                           "writer_max":4*n, "grade_max":grade_ceiling[domain],
                           "source_groups":len(groups[domain])}
    return {"coverage":metrics, "budget":budgets, "adjudicator_output_token_cap":OUTPUT_CAP,
            "largest_adjudicator_request_bytes":max(lengths), "new_physical_requests":0,
            "new_model_scores":0, "model_adjudications_observed":0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("check")
    emit = sub.add_parser("request", help="Print one private Qwen request. Do not publish this output.")
    emit.add_argument("uid")
    emit.add_argument("criterion", choices=("RELEASE", "APPLICABILITY"))
    writer = sub.add_parser("writer", help="Print one private Actor request. Do not publish this output.")
    writer.add_argument("uid")
    writer.add_argument("arm", choices=ARMS)
    writer.add_argument("--receipt", type=Path)
    args = parser.parse_args()
    if args.command in (None, "check"):
        print(json.dumps(check(), indent=2, sort_keys=True))
        return
    for uid, _, actor, packet, sources, ranks, service in development_inputs():
        if uid != args.uid:
            continue
        rows = candidates(packet["task"], sources, packet, ranks)
        if args.command == "request":
            if not rows:
                parser.error("No adjudication applies to this development UID")
            output = decision_request(packet, rows, args.criterion)
            print(f"request_sha256={sha(output)} reference_config_sha256={service}", file=sys.stderr)
        else:
            receipt = None
            if args.receipt:
                try:
                    receipt = json.loads(args.receipt.read_text())
                except (OSError, ValueError):
                    parser.error("Receipt file is missing or unreadable. Omit --receipt for planned fallback.")
            output, status = compile_writer(actor, packet, rows, args.arm, receipt, service=service)

            print(f"Writer path: {status}", file=sys.stderr)
        print(json.dumps(output, ensure_ascii=False))
        return
    parser.error("UID absent from the frozen development wave receipts")


if __name__ == "__main__":
    main()
