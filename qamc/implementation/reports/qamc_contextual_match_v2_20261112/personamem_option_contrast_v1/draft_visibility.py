"""Compare whether a full-memory task draft sees the author's choices before final selection."""
import argparse
import json
from collections import Counter
from pathlib import Path

import experiment as base
from paired import compare

HERE = Path(__file__).resolve().parent
RUN = base.RUN.with_name("personamem_draft_visibility_v1")
PRIVATE = RUN / "private"
ARMS = ("options_from_start", "options_after_draft")
DRAFT = """Work out how to answer the present user request using the available evidence. State the specific answer or action you would recommend, and briefly name the evidence that actually affects it. Respect changes over time, speaker and scope. If the input includes response options, you may use them to compare plausible interpretations, but work out the substantive answer in your own words. Produce a short working draft in at most 150 words for a later choice step."""
FINAL = """Select the most appropriate author-provided response to the current user message using the historical records. An earlier working draft is supplied for reference. Check it against the original evidence and present request. Correct it where necessary. Follow the final user's output instruction."""


def build():
    parent, jobs, notes = base.build()
    assert base.read(base.PRIVATE / "FREEZE.json") == parent
    drafts = {}
    pool = {uid: jobs[uid, "pool"] for uid in notes}
    for uid, job in pool.items():
        evidence, native = job["messages"]
        question, options = native["content"].rsplit("\n\n" + base.INSTRUCTION + "\n\n", 1)
        for arm in ARMS:
            task = question if arm == "options_after_draft" else question + "\n\nAvailable responses:\n" + options
            messages = [{"role": "system", "content": DRAFT}, evidence, {"role": "user", "content": task}]
            drafts[uid, arm] = dict(job, messages=messages, max_tokens=2048)
    pin = {
        "parent": base.sha(parent),
        "code": base.sha(Path(__file__).read_bytes()),
        "design": base.sha((HERE / "DRAFT_VISIBILITY_PROTOCOL.md").read_bytes()),
        "drafts": {uid: {arm: base.sha(drafts[uid, arm]) for arm in ARMS} for uid in notes},
        "service": parent["service"],
    }
    assert all(drafts[u, ARMS[0]]["messages"][:-1] == drafts[u, ARMS[1]]["messages"][:-1] for u in notes)
    return pin, drafts, pool


def execute(pin, drafts, pool):
    engine, probe = base.engine, base.probe
    engine.RUN = probe.RUN = RUN
    engine.OUT = probe.OUT = PRIVATE
    stages = []

    def stage(name, jobs):
        engine.CAP[name] = len({base.sha(job) for job in jobs.values()})
        return engine.stage(name, jobs, {
            "experiment_sha256": base.sha(pin),
            "service_reference_sha256": pin["service"],
        }, True, stages)

    with probe.runner_lock(RUN / "runner.lock"):
        result = PRIVATE / "RESPONSES.json"
        if result.exists():
            return
        draft_out = stage("Draft", drafts)
        finals = {}
        for key, draft in draft_out.items():
            if draft["status"] != "OK" or not (draft.get("answer") or "").strip():
                continue
            job = pool[key[0]]
            evidence, native = job["messages"]
            messages = [
                {"role": "system", "content": FINAL}, evidence,
                {"role": "assistant", "content": draft["answer"]},
                native,
            ]
            finals[key] = dict(job, messages=messages)
        answer_out = stage("Actor", finals) if finals else {}
        probe.freeze(result, [
            {"uid": uid, "arm": arm, "draft": draft_out[uid, arm],
             "answer": answer_out.get((uid, arm)), "final_sha256": base.sha(finals[uid, arm]) if (uid, arm) in finals else None}
            for uid, arm in drafts
        ])


def summarize():
    bank = {(r["uid"], r["arm"]): r for r in base.read(PRIVATE / "RESPONSES.json")}
    rows = base.read(HERE / "SEMANTIC_RESULTS.json")["rows"]
    references = base.read(base.SOURCE / "pilot_references_PRIVATE.json")
    parse = base.parse_author()
    for row in rows:
        uid = row["uid"]
        target = references[uid]["correct_answer"]
        for arm in ARMS:
            run = bank[uid, arm]
            reply = run["answer"] or {}
            answer = reply.get("answer") if reply.get("status") == "OK" else None
            letters = [letter for letter in "abcd" if parse(None, answer, letter)[0]] if answer else []
            row["options"][arm] = {
                "correct": bool(parse(None, answer, target)[0]) if answer else None,
                "letter": letters[0] if len(letters) == 1 else None,
                "status": reply.get("status", "NO_DRAFT"),
                "draft_status": run["draft"]["status"],
                "final_sha256": run["final_sha256"],
            }
    records = [(f.parts[-4], base.read(f)) for f in RUN.glob("*/visible/*/record.json")]
    ledger = {}
    for stage in ("Draft", "Actor"):
        units = [r for name, r in records if name == stage]
        ledger[stage] = {
            "physical": len(units),
            "status": Counter(r["status"] for r in units),
            "tokens": sum((r.get("usage") or {}).get("total_tokens") or 0 for r in units),
            "unknown_usage": sum((r.get("usage") or {}).get("total_tokens") is None for r in units),
            "retries": sum(r["automatic_retries"] for r in units),
        }
    pairs = {f"{arm}/{other}": compare(rows, arm, other) for arm in ARMS
             for other in (*ARMS, "pool", "difference_reader", "gate") if arm != other}
    return {"rows": rows, "pairs": pairs, "ledger": ledger}


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("action", choices=("freeze", "run", "report"))
    args = cli.parse_args()
    pin, drafts, pool = build()
    PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    if args.action == "freeze":
        base.probe.freeze(PRIVATE / "FREEZE.json", pin)
        print(f"{len(pool)} tasks, {len(drafts)} draft assignments")
    else:
        assert pin == base.read(PRIVATE / "FREEZE.json")
        if args.action == "run":
            execute(pin, drafts, pool)
        else:
            (HERE / "DRAFT_VISIBILITY.json").write_text(json.dumps(summarize(), indent=2, sort_keys=True) + "\n")
