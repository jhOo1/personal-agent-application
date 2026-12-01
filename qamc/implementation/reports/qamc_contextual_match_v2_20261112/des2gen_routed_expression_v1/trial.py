"""A frozen format-only postprocessor on archived, source-bound Des2Gen messages."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

from markdown_it import MarkdownIt
from wide_development import READ, ROOT, ext, sha
from external_reference_coverage import bench_coverage

HERE = Path(__file__).resolve().parent
RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
B2 = ROOT / "common_writer_composition_v1/private/FROZEN.json"
GATE = ROOT / "gate_packet_writer_transfer_v1/private/FROZEN.json"
BASELINES = HERE.parent / "paper_baseline_validation_156_v1/RESULT_ROWS.json"
RENDER_PATH = HERE.parent / "routed_presentation_permission_v1/trial.py"
BODY_PATH = HERE.parent / "expression_terminal_render_v1/render.py"
TRANSFORM = run_path(str(RENDER_PATH))["transform"]
TRANSFER = ext.TRANSFER
MARKDOWN = MarkdownIt("commonmark")
PLAIN, STYLED = "PLAIN_REPEAT", "DES2GEN_FORMATTED"
FIELDS = ("BenchAttr0", "BenchAttr1", "BenchAttr2", "BenchAttr3", "BenchAttr4", "BenchComplete")


def visible_strong(answer):
    def has_strong(token):
        return token.type == "strong_open" or any(has_strong(child) for child in token.children or [])
    return any(has_strong(token) for token in MARKDOWN.parse(answer))


def format_body(task, sources, packet, answer):
    if packet["task"] != task:
        raise ValueError("Upstream task mismatch")
    visible = [s["memory_id"] for s in packet["history"]]
    if [s for s in sources if s["memory_id"] in visible] != packet["history"]:
        raise ValueError("Selected evidence differs from the ordered original texts")
    selected, styled = TRANSFORM(task, sources, packet["uses"], visible, answer)
    if styled == answer:
        return styled, None, False
    offset = next(i for i, (x, y) in enumerate(zip(answer, styled)) if x != y)
    stop = styled.index("**", offset + 2)
    if (styled[offset:offset+2] != "**" or len(styled) != len(answer) + 4
            or styled[:offset] + styled[offset+2:stop] + styled[stop+2:] != answer
            or visible_strong(answer) or not visible_strong(styled)):
        raise ValueError("Edited letter must preserve every base character and expose visible emphasis")
    return styled, [offset, stop-2], selected != answer


def target(uid, method, answer):
    return {"uid": uid, "method": method, "actor_status": "OK", "answer": answer}


def grading_context(uids):
    cases, protocol, _ = TRANSFER.context("BenchPreS")
    return {u: cases[u] for u in uids}, {**protocol, "model": ext.ALIAS}


def prepare():
    b2 = READ(B2)
    gate = READ(GATE)
    if b2["service"] != gate["service"] or b2["service"] != ext.PROBE.read_reference()[1]:
        raise ValueError("Parent scoring service changed")
    ids = set(gate["cards"])
    cards = {u: b2["cards"][u] for u in ids}
    if len(ids) != 31 or len({c["group"] for c in cards.values()}) != 8 or any(
            c["domain"] != "BenchPreS" or c["partition"] != "development" for c in cards.values()):
        raise ValueError("Wrong development allocation")
    baseline = {r["uid"]: r for r in READ(BASELINES) if r["uid"] in ids and r["method"] == "DES2GEN_FULL"}
    if set(baseline) != ids:
        raise ValueError("Des2Gen must account for every assignment")
    inventory, jobs = {}, []
    for uid in sorted(ids):
        c, row = cards[uid], baseline[uid]
        p = json.loads(c["policies"]["ORIGINAL"]["messages"][1]["content"])
        if p["task"] != c["task"] or not isinstance(p["uses"], dict):
            raise ValueError("B2 expression input unavailable")
        item = {"group": c["group"], "actor_status": row["actor_status"], "reader_status":row["read_status"],
                "format_input_sha256": sha([c["task"], c["sources"], p["uses"], p["history"]]),
                "expression_active": "expression" in p["uses"], "changed": False}
        inventory[uid] = item
        if row["actor_status"] != "OK":
            if row.get("answer") or row.get("score"):
                raise ValueError("Failed writer supplied an answer or a score")
            continue
        if (row["actor_request_sha256"] != sha(row["actor_request"])
                or row["view"]["source_evidence"] != c["sources"]
                or {k: row["view"][k] for k in c["task"]} != c["task"]):
            raise ValueError("Des2Gen Actor is not bound to the public task and sources")
        answer = row["answer"]
        styled, span, visible_only = format_body(c["task"], c["sources"], p, answer)
        item.update(plain_sha256=sha(answer), styled_sha256=sha(styled), changed=span is not None,
                    span=span, changed_with_selected_only=visible_only)
        if span is not None:
            jobs.extend((target(uid, PLAIN, answer), target(uid, STYLED, styled)))
    # These archive checks take place after the online edits have been fixed.
    refs = bench_coverage(ids)["DES2GEN_FULL"]
    if {u:v["plain_sha256"] for u,v in inventory.items() if "plain_sha256" in v} != refs:
        raise ValueError("A base answer lacks independently aligned Actor and grade receipts")
    cases, protocol = grading_context(ids)
    wires, _ = TRANSFER.grading_jobs("BenchPreS", jobs, cases, protocol)
    if len(wires) != 108 or len({sha(w) for w in wires.values()}) != len(wires):
        raise ValueError("Expected 108 distinct score requests for nine registered changed drafts")
    for uid in {r["uid"] for r in jobs}:
        old, _ = TRANSFER.grading_jobs("BenchPreS", [baseline[uid]], cases, protocol)
        for field in FIELDS:
            if old[uid, "DES2GEN_FULL", field] != wires[uid, PLAIN, field]:
                raise ValueError("Registered ordinary regrade differs from the original scoring contract")
    ranking = sorted({(u, f) for u, _, f in wires}, key=lambda x: sha([HERE.name,*x]))
    order = []
    for i, (u, f) in enumerate(ranking):
        for arm in ((PLAIN, STYLED) if i % 2 == 0 else (STYLED, PLAIN)):
            order.append([u, arm, f, sha(wires[u, arm, f])])
    return {"service": b2["service"], "inventory": inventory, "targets": jobs, "order": order,
            "limits": {"BenchAttrs": len(order)}, "parents": {"b2":sha(b2), "gate":sha(gate)},
            "files": {f.name if f.parent == HERE else str(f.relative_to(HERE.parent)):sha(f.read_bytes())
                      for f in (HERE/"trial.py", HERE/"run.sh", HERE/"PROTOCOL.md", RENDER_PATH, BODY_PATH)}}


def execute(pin):
    runner = run_path(str(HERE.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
    runner.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    dispatch = runner(pin)
    rows = [dict(row) for row in pin["targets"]]
    cases, protocol = grading_context(set(pin["inventory"]))
    def fresh(jobs):
        ordered = {}
        for uid, arm, field, digest in pin["order"]:
            wire = jobs[uid, arm, field]
            if sha(wire) != digest:
                raise ValueError("Scoring request changed after registration")
            ordered[uid, f"{arm}/{field}"] = wire
        if len(ordered) != len(jobs):
            raise ValueError("Incomplete scoring allocation")
        # Registered current draws of both texts must not be replaced by historical samples.
        receipts = dispatch.stage("BenchAttrs", ordered, score=False)
        return {key: receipts[key[0], key[1]+"/"+key[2]] for key in jobs}
    TRANSFER.grade("BenchPreS", rows, cases, protocol, fresh)
    ext.PROBE.freeze(PRIVATE/"SETTLED.json", {"rows":rows,"dispatch":dispatch.stats,"ledger":dispatch.ledger})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze","run","check","read"))
    args=parser.parse_args()
    if args.action == "read":
        from summarize import summarize
        print(json.dumps(summarize(READ(PRIVATE/"FROZEN.json"), READ(PRIVATE/"SETTLED.json")), indent=2))
        return
    pin=prepare()
    PRIVATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    with ext.PROBE.runner_lock(RUN/"runner.lock"):
        if args.action=="freeze":
            ext.PROBE.freeze(PRIVATE/"FROZEN.json", pin)
        elif pin != READ(PRIVATE/"FROZEN.json"):
            raise ValueError("Frozen inputs or implementation changed")
        elif args.action=="run" and not (PRIVATE/"SETTLED.json").is_file():
            execute(pin)
    print(json.dumps({"digest":sha(pin),"assigned":len(pin["inventory"]),
                      "changed":sum(x["changed"] for x in pin["inventory"].values()),
                      "status":Counter(x["actor_status"] for x in pin["inventory"].values()),
                      "fresh_grade_slots":len(pin["order"])},sort_keys=True))


if __name__ == "__main__":
    main()
