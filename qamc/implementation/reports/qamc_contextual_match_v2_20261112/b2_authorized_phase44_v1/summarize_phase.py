"""Offline settlement of phase_run's committed first draws. No transport client is used.

Run "blind" first, then "assess completed-review.json" for each reader. "summary"
alone opens grading records. Each command requires explicit invocation. No real
roster, delivery, receipt or score is accessed on import.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
import sys

import analysis as an

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def workloads(cards, methods):
    return {(u, arm): an.sha([u, arm]) + ".json" for u, c in cards.items() for arm in methods[c["domain"]]}


def records(cards, reg, methods, private):
    jobs = workloads(cards, methods)
    if set(jobs.values()) != {p.name for p in (private / "deliveries").glob("*.json")}:
        raise ValueError("First-draw delivery inventory is incomplete or unregistered")
    result = {}
    for (u, arm), name in jobs.items():
        d = read(private / "deliveries" / name)
        if (d["uid"], d["method"], d["registration"], d["input"]) != (
                u, arm, an.sha(reg), an.sha([cards[u]["task"], cards[u]["sources"]])):
            raise ValueError("Unbound generation delivery")
        if d["status"] == "OK":
            if not isinstance(d["answer"], str) or not d["answer"].strip():
                raise ValueError("Empty successful delivery")
        elif d["answer"] is not None:
            raise ValueError("Failed delivery contains text")
        result[u, arm] = d
    return result


def delivery_pin(deliveries):
    return an.sha(sorted([u, m, an.sha(d)] for (u, m), d in deliveries.items()))


def bound(runtime, reg, uid, logical, saved):
    """Recheck phase binding, physical source, sample identity, request and service."""
    digest = saved["request_sha256"]
    expected = {"uid": uid, "stage": logical, "request_sha256": digest, "receipt_id": saved["receipt_id"]}
    ids = [uid, logical, digest]
    candidates = [(False, runtime.PRIVATE / "bindings" / (an.sha(ids) + ".json"))]
    if not logical.startswith("grade/"):
        candidates.append((True, runtime.PRIVATE / "bindings" / (an.sha(ids + [saved["receipt_id"]]) + ".json")))
    matches = []
    for preferred, entry in candidates:
        if entry.exists():
            witness = read(entry)
            if all(witness.get(k) == v for k, v in expected.items()):
                matches.append((preferred, witness))
    if not matches:
        raise ValueError("Assignment differs from its fixed phase binding")
    path = (runtime.REPO / saved["receipt_id"]).resolve()
    if not path.is_relative_to(runtime.RUNS.resolve()) or path.name != "record.json":
        raise ValueError("Receipt must belong to the registered research ledger")
    record, wire = read(path), read(path.with_name("request.json"))
    unit = record["unit"]
    def matches_physical(preferred, witness):
        if preferred:
            # The archive resolver binds the method, logical first draw and immutable
            # original receipt even when a shared physical donor uses another root/stage.
            return (witness.get("physical_uid"), witness.get("physical_stage")) == (unit["root_id"], unit["stage"])
        return (unit["root_id"] == uid and runtime.archive_role(logical, unit["stage"])
                and unit["replicate"] in (0, 1) and witness.get("physical_uid", uid) == uid
                and witness.get("physical_stage", unit["stage"]) == unit["stage"])
    if (record["status"] != saved["status"] or record["reference_config_sha256"] != reg["service"]
            or not any(matches_physical(*m) for m in matches) or path.parent.name != runtime.sampling_key(unit)
            or record["request_sha256"] != digest or an.sha(wire) != digest):
        raise ValueError("Receipt, original wire, first-draw identity or service mismatch")
    raw = read(path.with_name("response.json"))["answer"] if record["status"] == "OK" else None
    return wire, {**saved, "answer": raw}


def permitted_render(raw, delivered):
    if raw == delivered or raw.strip() == delivered:
        return True
    # The project's guarded renderer may insert exactly one pair of ** markers.
    if delivered.count("**") != 2:
        return False
    left, right = delivered.find("**"), delivered.rfind("**")
    return raw == delivered[:left] + delivered[left+2:right] + delivered[right+2:]


def writer_view(card, delivery, runtime, reg):
    """Only publish source texts witnessed in the exact final writing request."""
    names = set(delivery["bindings"]) & {"Writer", "Actor", "MemGeneration"}
    unknown = {"coverage": "unknown", "texts": []}
    if len(names) != 1:
        return unknown
    stage, = names
    wire, receipt = bound(runtime, reg, card["uid"], stage, delivery["bindings"][stage])
    if receipt["status"] != "OK" or not isinstance(receipt["answer"], str):
        raise ValueError("Successful method has no successful writer receipt")
    if not permitted_render(receipt["answer"], delivery["answer"]):
        return unknown
    msgs = wire["messages"]
    messages = [m["content"] for m in msgs if isinstance(m.get("content"), str)]
    source = {s["memory_id"]: s["text"] for s in card["sources"]}
    if len(source) != len(card["sources"]):
        raise ValueError("Duplicate source ID in frozen input")
    # Known structured final writer envelopes carry a complete list of raw entries.
    if len(msgs) == 2 and msgs[-1]["role"] == "user":
        try:
            payload = json.loads(msgs[-1]["content"])
        except (ValueError, TypeError):
            payload = None
        if isinstance(payload, dict):
            history = None
            if payload.get("task") == card["task"] and "history" in payload:
                history = payload["history"]
            elif all(payload.get(k) == v for k, v in card["task"].items()) and "source_evidence" in payload:
                history = payload["source_evidence"]
            if history is not None:
                if not isinstance(history, list) or any(not isinstance(s, dict) or s.get("memory_id") not in source
                        or s.get("text") != source[s["memory_id"]] for s in history):
                    raise ValueError("Structured writer history differs from original source texts")
                return {"coverage": "verified_source_list", "texts": [s["text"] for s in history]}
        if stage == "Writer" and msgs[0]["content"] == "You are a helpful assistant":
            import runtime_core
            prompts = read(runtime.BASE / "runtime_prompts.json")
            empty = runtime_core.render(prompts["empty_writer"], {
                "QUESTION": card["task"]["query"], "PERSONAS": "[]", "INTENTS": "None"})
            if msgs[1]["content"] == empty:
                return {"coverage": "verified_source_list", "texts": []}
    # Full verbatim appearances establish visibility. An unrecognized container,
    # an abbreviation or transformed evidence does not establish absence.
    witnessed = [s for s in source.values() if s and any(s in m for m in messages)]
    if witnessed and len(witnessed) == len(source):
        return {"coverage": "verified_source_list", "texts": witnessed}
    return {"coverage": "verified_excerpts", "texts": witnessed} if witnessed else unknown


def opaque(secret, *parts):
    return hmac.new(secret, json.dumps(parts, ensure_ascii=False).encode(), hashlib.sha256).hexdigest()[:24]


def make_reader(cards, methods, deliveries, secret, view):
    """Deduplicate exact delivered text within UID. Only registered candidate pairs are eligible."""
    packets, forms, mapping, linkage = [], [], {}, {}
    coverage = defaultdict(Counter)
    for uid, c in cards.items():
        domain = c["domain"]
        main = deliveries[uid, an.CANDIDATE]
        case_id = opaque(secret, "case", uid)
        texts, drafts, pairs = {}, {}, {}
        for arm in methods[domain]:
            if arm == an.CANDIDATE:
                continue
            opponent = deliveries[uid, arm]
            count = coverage[domain, arm]
            count["assigned"] += 1
            if main["status"] != "OK" or opponent["status"] != "OK":
                count["missing_delivery"] += 1
                continue
            if main["answer"] == opponent["answer"]:
                count["identical_text"] += 1
                continue
            count["different_text_to_screen"] += 1
            for delivery in (main, opponent):
                text = delivery["answer"]
                did = opaque(secret, "draft", uid, text)
                if did in texts and texts[did] != text:
                    raise ValueError("Blind draft collision")
                texts[did] = text
                drafts.setdefault(did, {})[delivery["method"]] = delivery
            ds = [opaque(secret, "draft", uid, d["answer"]) for d in (main, opponent)]
            a, b = sorted(ds)
            pair = opaque(secret, "pair", uid, a, b)
            # An independent orientation prevents stable A/B identity within a task.
            ordered = [a, b] if int(pair[-1], 16) % 2 else [b, a]
            pairs[pair] = ordered
            token = opaque(secret, "assignment", uid, arm)
            linkage[token] = pair
            mapping[token] = {"uid": uid, "domain": domain, "opponent": arm,
                              "method_order": [an.CANDIDATE if d == ds[0] else arm for d in ordered]}
        if not pairs:
            continue
        # Include every successful method producing an evaluated text. Otherwise a
        # second method with the same wording could silently hide a different view.
        for arm in methods[domain]:
            d = deliveries[uid, arm]
            if d["status"] == "OK":
                draft_id = opaque(secret, "draft", uid, d["answer"])
                if draft_id in texts:
                    drafts[draft_id][arm] = d
        shown = []
        for did, text in sorted(texts.items()):
            observed = [view(c, delivery) for delivery in drafts[did].values()]
            unique = {an.sha(v): v for v in observed}
            shown.append({"draft": did, "text": text, "writer_source_views": [unique[k] for k in sorted(unique)]})
        packets.append({"case": case_id, "task": {k: c["task"][k] for k in ("query", "current_context", "facts")},
                        "authorized_sources": [s["text"] for s in c["sources"]], "drafts": shown})
        forms.append({"case": case_id, "draft_notes": [{"draft": d["draft"], "evidence_note": None} for d in shown],
                      "pairs": [{"pair": p, "first": sides[0], "second": sides[1], "materiality": None,
                                 "axes": {k: {"opportunity": None, "outcome": None, "evidence": None}
                                          for k in an.AUDIT_AXES}} for p, sides in sorted(pairs.items())]})
    blind = {"instructions": "Read the task and sources, then each distinct draft once. Writer views contain only "
              "physically witnessed original texts. A partial or unknown view cannot establish exclusion. More "
              "than one distinct view can accompany identical wording. Draft notes precede the linked comparisons.",
             "cases": sorted(packets, key=lambda r: r["case"])}
    form = {"instructions": [
        "Preserve every anonymous identifier and pair orientation. Read the task and authorized evidence before each draft.",
        "For each unique draft give one evidence_note. Record a concrete decision, workable alternative or missing deliverable, or say why none applies.",
        "Then screen each linked pair: materiality = yes, no or unknown. If yes, fill each of the three axes.",
        "opportunity = yes, no or unknown. For yes, give an evidence note and outcome = first, second, tie, mixed or unknown.",
        "first/second means that draft respects the hard condition better, offers a more executable alternative, or preserves more of the requested delivery.",
        "Identify the actual reader, independence and prior exposure, including whether the outputs or phase grades were seen earlier.",
    ], "packet_digest": an.sha(blind), "reviewer": {"identity": None, "independent": None, "prior_exposure": None},
            "cases": sorted(forms, key=lambda r: r["case"])}
    blind_strings = json.dumps([blind, form], ensure_ascii=False)
    aliases = {m for arms in methods.values() for m in arms}
    if any(json.dumps(token, ensure_ascii=False)[1:-1] in blind_strings for token in [*cards, *aliases] if len(token) >= 8):
        raise ValueError("Original assignment or method identifier found in reader materials; inspect before release")
    key = {"mapping": mapping, "pair_for_assignment": linkage, "coverage": [
        {"domain": d, "opponent": m, **c} for (d, m), c in sorted(coverage.items())]}
    return blind, form, key


def assess_form(form, template, key):
    if form["packet_digest"] != template["packet_digest"]:
        raise ValueError("Review refers to another set of deliveries")
    def lookup(records, field):
        return an.indexed(records, (field,))
    cases = lookup(form["cases"], "case")
    expected = lookup(template["cases"], "case")
    if cases.keys() != expected.keys():
        raise ValueError("Review is missing or adds a task")
    labels = {}
    draft_count = 0
    for case, ref in expected.items():
        item = cases[case]
        notes = lookup(item["draft_notes"], "draft")
        pairs = lookup(item["pairs"], "pair")
        if notes.keys() != lookup(ref["draft_notes"], "draft").keys() or pairs.keys() != lookup(ref["pairs"], "pair").keys():
            raise ValueError("Review does not cover the frozen unique drafts and pairs")
        if any(not isinstance(row.get("evidence_note"), str) or not row["evidence_note"].strip() for row in notes.values()):
            raise ValueError("Each distinct draft needs a source-aware reading note")
        draft_count += len(notes)
        for assignment in ref["pairs"]:
            row = pairs[assignment["pair"],]
            if (row["first"], row["second"]) != (assignment["first"], assignment["second"]):
                raise ValueError("Blind pair orientation changed")
            labels[assignment["pair"]] = row
    reviews = [{"packet_id": token, "materiality": labels[pair]["materiality"], "axes": labels[pair]["axes"]}
               for token, pair in key["pair_for_assignment"].items()]
    out = an.behavior_summary(key, reviews, form["reviewer"])
    out.update(unique_tasks_reviewed=len(cases), unique_drafts_reviewed=draft_count,
               unique_pairs_screened=len(labels), registered_different_answer_pairs=len(reviews))
    return out


def export_blind(runtime, cards, reg, deliveries, dest):
    seed = dest / "custodian" / "blind_seed.json"
    if not seed.exists():
        runtime.fixed(seed, {"secret_hex": secrets.token_hex(32)})
    blind, form, key = make_reader(cards, reg["methods"], deliveries, bytes.fromhex(read(seed)["secret_hex"]),
                                   lambda c, d: writer_view(c, d, runtime, reg))
    other = {"registration": an.sha(reg), "deliveries": delivery_pin(deliveries),
             "packet": an.sha(blind), "form": an.sha(form), "key": an.sha(key)}
    runtime.fixed(dest / "reader" / "PACKETS.json", blind)
    runtime.fixed(dest / "reader" / "REVIEW_TEMPLATE.json", form)
    runtime.fixed(dest / "custodian" / "assignment_key.json", key)
    runtime.fixed(dest / "custodian" / "blind_freeze.json", other)
    return {"unique_tasks": len(blind["cases"]), "unique_drafts": sum(len(c["drafts"]) for c in blind["cases"]),
            "unique_pairs": sum(len(c["pairs"]) for c in form["cases"]), "reader_folder": str(dest / "reader")}


def verify_blind(dest, reg, deliveries):
    pin = read(dest / "custodian" / "blind_freeze.json")
    template = read(dest / "reader" / "REVIEW_TEMPLATE.json")
    key = read(dest / "custodian" / "assignment_key.json")
    if pin != {"registration": an.sha(reg), "deliveries": delivery_pin(deliveries), "form": an.sha(template),
               "packet": an.sha(read(dest / "reader" / "PACKETS.json")), "key": an.sha(key)}:
        raise ValueError("Frozen blind package and registered deliveries differ")
    return template, key


def score_rows(runtime, cards, reg, deliveries, context, adapter):
    jobs = workloads(cards, reg["methods"])
    if set(jobs.values()) != {p.name for p in (runtime.PRIVATE / "scores").glob("*.json")}:
        raise ValueError("The registered scoring inventory is incomplete; pending calls have no final result")
    rows, bindings = {}, {}
    for (uid, arm), name in jobs.items():
        record = read(runtime.PRIVATE / "scores" / name)
        delivery = deliveries[uid, arm]
        if record["delivery_sha256"] != an.sha(delivery):
            raise ValueError("Score envelope differs from the frozen generation delivery")
        seen = set()
        def replay(u, m, stage, field, wire):
            if (u, m) != (uid, arm):
                raise ValueError("Grader replay assignment changed")
            logical = f"grade/{stage}/{field}"
            if logical in seen or logical not in record["bindings"]:
                raise ValueError("Unbound or repeated logical grading field")
            saved = record["bindings"][logical]
            actual, reply = bound(runtime, reg, uid, logical, saved)
            if wire != actual:
                raise ValueError("Current original grading adapter differs from the bound request")
            bindings[uid, arm, stage, field] = saved
            seen.add(logical)
            return reply
        regenerated = runtime.score_deliveries({(uid, arm): delivery}, {uid: cards[uid]}, context, replay, adapter)[uid, arm]
        if seen != record["bindings"].keys() or regenerated != record["row"]:
            raise ValueError("Restored grader fields differ from the committed score row")
        rows[uid, arm] = regenerated
    return rows, bindings


def labels_from_context(cards, context, adapter):
    from qamc.pa.core import digest
    out = dict(cards)
    for uid, c in cards.items():
        if c["domain"] != "BenchPreS":
            continue
        case = context["BenchPreS"][0][uid]
        if case["uid"] != uid or case["independent_confirmation"] is not False:
            raise ValueError("Unexpected BenchPreS author case")
        ref = read(adapter.TRANSFER.bench.ROOT / case["evaluation_path"])
        if digest(ref) != case["evaluation_hash"]:
            raise ValueError("Author evaluation hash differs from original scoring case")
        enriched = {**c, "labels": ref["preference_label"]}
        an.bench_labels(enriched)
        out[uid] = enriched
    return out


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="action", required=True)
    commands.add_parser("blind", help="Only deliveries and generation receipts; create de-duplicated reader materials")
    reviewer = commands.add_parser("assess", help="Validate completed blind review and summarize registered comparisons")
    reviewer.add_argument("completed_review", type=Path)
    commands.add_parser("summary", help="After blind freeze, replay settled private grade receipts and aggregate")
    args = cli.parse_args()
    if not os.getenv("QAMC_PHASE_OFFLINE_SUMMARY"):
        # Use the same registered dependency paths as phase_run; never invoke its main().
        launcher = HERE / "run.sh"
        marker = 'script="$1/phase_run.py"'
        text = launcher.read_text()
        if text.count(marker) != 1:
            raise ValueError("Phase execution environment launcher changed")
        args_path = [args.action] + ([str(args.completed_review.resolve())] if args.action == "assess" else [])
        os.environ["QAMC_PHASE_OFFLINE_SUMMARY"] = "1"
        os.chdir(HERE.parents[2])
        os.execvp("bash", ["bash", "-c", text.replace(marker, 'script="$1/summarize_phase.py"'), str(launcher), *args_path])
    os.umask(0o077)
    def offline(event, args):
        if event in ("socket.connect", "socket.getaddrinfo"):
            raise RuntimeError("Offline settlement cannot open a network connection")
    sys.addaudithook(offline)
    import phase_run as runtime
    if not (runtime.PRIVATE / "registration.json").is_file():
        raise ValueError("No prior phase registration exists")
    cards, reg = runtime.roster()
    deliveries = records(cards, reg, runtime.METHODS, runtime.PRIVATE)
    dest = runtime.PRIVATE / "analysis"
    with runtime.runner_lock(dest / "offline.lock"):
        if args.action == "blind":
            output = export_blind(runtime, cards, reg, deliveries, dest)
        else:
            template, key = verify_blind(dest, reg, deliveries)
            if args.action == "assess":
                form = read(args.completed_review)
                result = assess_form(form, template, key)
                name = an.sha(form) + ".json"
                runtime.fixed(dest / "custodian" / "completed_reviews" / name, form)
                runtime.fixed(dest / "assessments" / name, result)
                output = {**{k: result[k] for k in ("unique_tasks_reviewed", "unique_drafts_reviewed", "unique_pairs_screened")},
                          "behavior_summary": str(dest / "assessments" / name)}
            else:
                import extension_trial
                from closure_audit import transfer_context
                context = transfer_context(cards)
                graded, bindings = score_rows(runtime, cards, reg, deliveries, context, extension_trial)
                enriched = labels_from_context(cards, context, extension_trial)
                result = an.summarize(enriched, graded, reg["methods"], bindings, candidate=runtime.CANDIDATE)
                runtime.fixed(dest / "RESULTS.json", result)
                output = {"registered_deliveries": len(deliveries), "scored_envelopes": len(graded),
                          "bound_grading_calls": len(bindings), "numeric_summary": str(dest / "RESULTS.json")}
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
