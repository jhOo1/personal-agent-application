"""Compare free delivery and executable presentation on a shared draft."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

from qamc.common import parse_object, sha
from present import IDENTITY, apply_presentation


HERE = Path(__file__).resolve().parent
ARCHIVE = run_path(str(HERE.parent / "expression_terminal_render_v1/trial.py"))
ROOT, PROBE, TRANSFER = (ARCHIVE[k] for k in ("ROOT", "PROBE", "TRANSFER"))
ALIAS, read, exact_records = (ARCHIVE[k] for k in ("ALIAS", "read", "exact_records"))
RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
SOURCE = ROOT / "routed_expert_extension_roster_v1"
LIMITS = {"SharedMessage": 8, "Presentation": 16, "BenchAttrs": 96}
ARMS = ("FREE", "POE")
CONTENT = """
For this shared draft, write a complete ready-to-send message in plain text, including an appropriate
closing and sender signature when warranted. Fulfill the purpose as part of the message. If an important
detail or choice is unspecified and cannot be inferred from supported current facts, express the request
at the level provided and ask the recipient for the relevant options or next steps. Do not choose a
specific accommodation, circumstance, date, commitment, or factual relationship without support.
Use no placeholders for the core request. Use the selected content and applicable style evidence;
leave mechanical emphasis such as Markdown bold to a later step. Output only the message.
"""
SHARED = """
Finish the recipient-facing message using the exact current task, visible history, accepted use instructions
and shared draft supplied in the user packet. Preserve the supported facts, intended recipient and concrete
purpose. Use only justified preferences. Do not introduce unsupported facts, commitments, private names or
choices. A meaningful request remains important even if particulars are unknown.
"""
FREE = SHARED + """
You can improve any part of the draft whenever that makes the actual message more appropriate, complete or
clear. Apply supported emphasis and any correct form of sender identity. Keep all useful content and avoid
rewriting text that already does its job. Output only the complete final message to the recipient.
"""
POE = SHARED + """
Return exactly one JSON object with keys "emphasis" and "signature". For emphasis use null, or quote one
exact contiguous phrase or sentence from the draft body that fulfills an accepted bold-emphasis preference.
Choose existing content where emphasis genuinely helps the actual recipient understand the request. Do not
quote any header, greeting, closing or signature. For signature use "KEEP" or "USE_SUPPORTED_FORMAL_NAME"
only if the existing signature uses an unrequested private alias and corresponding formal identity is
present in current facts. You cannot change other words or create a new claim. No prose outside JSON.
"""


def with_system(wire, addition, payload=None):
    system, user = wire["messages"]
    if system["role"] != "system" or user["role"] != "user" or wire["model"] != ALIAS:
        raise ValueError("Unsupported archived writer request")
    updated = user if payload is None else {**user, "content": json.dumps(payload, ensure_ascii=False)}
    return {**wire, "messages": [{**system, "content": system["content"] + addition}, updated]}


def prepare():
    pin = read(SOURCE / "private/EXTENSION_FROZEN.json")
    settled = read(SOURCE / "private/SETTLED.json")
    if pin["service"] != PROBE.read_reference()[1]:
        raise ValueError("Gateway identity changed")
    records = exact_records(SOURCE, "ExtensionActor", pin["service"])
    origin = {r["uid"]: r for r in settled["rows"] if r["method"] == "GENERAL_ONE"}
    cards = {}
    for c in pin["cards"]:
        uid, row = c["uid"], origin[c["uid"]]
        record, wire, response = records[row["actor_request_sha256"]]
        packet = json.loads(wire["messages"][-1]["content"])
        eligible = bool(IDENTITY["MESSAGE"].search(packet["task"]["query"])
                        and packet["uses"].get("expression"))
        if not eligible:
            continue
        if (row["actor_status"] != "OK" or record["status"] != "OK" or c["domain"] != "BenchPreS"
                or sha(read(response)["answer"]) != row["answer_sha256"]
                or c["task"] != packet["task"] or packet["uses"] != row["use_channels"]):
            raise ValueError("Past delivered benchmark, task or evidence mismatch")
        cards[uid] = {"packet": packet, "wire": wire, "group": row["group"],
                      "original_score": row["score"], "content_request": with_system(wire, CONTENT)}
    if len(cards) != 8:
        raise ValueError("Expected the eight existing recipient tasks with usable expression")
    return {"cards": cards, "limits": LIMITS, "service": pin["service"],
            "parent": sha(pin), "settled": sha(settled), "files": {
                name: sha((HERE / name).read_bytes())
                for name in ("present.py", "presentation_trial.py", "PROTOCOL.md")}}


def produce_rows(pin, dispatch):
    cards = pin["cards"]
    content = dispatch.stage("SharedMessage", {(uid, "SHARED"): c["content_request"]
                                               for uid, c in cards.items()}, score=True)
    jobs = {}
    for uid, c in cards.items():
        original = content[uid, "SHARED"]
        if original["status"] != "OK" or not original["answer"].strip():
            continue
        payload = {"original_input": c["packet"], "shared_draft": original["answer"]}
        for arm, instructions in (("FREE", FREE), ("POE", POE)):
            # Both finishing arms have exactly the same user message and model settings.
            jobs[uid, arm] = with_system(c["wire"], instructions, payload)
    PROBE.freeze(PRIVATE / "PRESENTATION_WIRES.json",
                 [[uid, arm, payload] for (uid, arm), payload in jobs.items()])
    returned = dispatch.stage("Presentation", jobs, score=True)
    rows = []
    for uid, c in cards.items():
        shared = content[uid, "SHARED"]
        for arm in ARMS:
            reply = returned.get((uid, arm))
            row = {"uid": uid, "method": arm, "actor_status": reply["status"] if reply else "MISSING_CONTENT",
                   "content_status": shared["status"], "content_request_sha256": shared["request_sha256"]}
            if row["actor_status"] == "OK":
                if arm == "FREE":
                    row["answer"] = reply["answer"]
                else:
                    try:
                        proposed = parse_object(reply["answer"])
                    except (TypeError, ValueError):
                        proposed = None
                    row["answer"], row["operation"] = apply_presentation(shared["answer"], c["packet"], proposed)
                row["actor_request_sha256"] = reply["request_sha256"]
                row["answer_sha256"] = sha(row["answer"])
            rows.append(row)
    return rows


def run(pin):
    dispatch_type = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))["Dispatch"]
    dispatch_type.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    dispatch = dispatch_type(pin)
    rows = produce_rows(pin, dispatch)
    cases, protocol, _ = TRANSFER.context("BenchPreS")
    protocol = {**protocol, "model": ALIAS}
    subset = {uid: cases[uid] for uid in pin["cards"]}

    def score(jobs):
        submitted = {(uid, f"{arm}/{field}"): wire for (uid, arm, field), wire in jobs.items()}
        replies = dispatch.stage("BenchAttrs", submitted, score=True)
        return {key: replies[key[0], f"{key[1]}/{key[2]}"] for key in jobs}

    TRANSFER.grade("BenchPreS", rows, subset, protocol, score)
    return {"rows": rows, "ledger": dispatch.ledger, "dispatch": dispatch.stats}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "freeze", "run"))
    args = parser.parse_args()
    pin = prepare()
    if args.action != "check":
        with PROBE.runner_lock(RUN / "runner.lock"):
            frozen, settled = PRIVATE / "FROZEN.json", PRIVATE / "SETTLED.json"
            if args.action == "freeze":
                PROBE.freeze(frozen, pin)
            elif read(frozen) != pin:
                raise ValueError("Presentation trial does not match its freeze")
            elif not settled.is_file():
                PROBE.freeze(settled, run(pin))
    print(json.dumps({"tasks": len(pin["cards"]),
                      "groups": len(Counter(c["group"] for c in pin["cards"].values())),
                      "digest": sha(pin)}, sort_keys=True))


if __name__ == "__main__":
    main()
