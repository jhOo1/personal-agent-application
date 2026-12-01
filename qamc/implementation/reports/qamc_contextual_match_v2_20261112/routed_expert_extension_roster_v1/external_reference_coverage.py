"""Verify additional published comparison paths on the already proposed cohort."""
from collections import Counter, defaultdict
import json

from inventory import CONTROL, HERE, READ, ROOT, sha


TRANSFER = CONTROL["PARENT"]["grading"].__globals__["archive"].transfer
BENCH_METHODS = {"DES2GEN_FULL", "PAPER_SELECTIVITY", "MEMADAPTER_FULL", "RPR_PAPER_FULL"}


def bench_coverage(uids):
    cases, protocol, scores = TRANSFER.context("BenchPreS")
    panel = {uid: cases[uid] for uid in uids}
    archive = TRANSFER.archived_answers("BenchPreS", panel)
    cache, conflicts = TRANSFER.matching_grading_receipts("BenchPreS", panel, protocol, archive)
    rated = {(r["uid"], r["method"]): r["score"] for r in scores if r["score"] is not None}
    older_actors = set()
    for path in sorted((TRANSFER.bench.RUN / "generation/outputs").glob("*.json")):
        record = READ(path)
        if record["status"] == "OK":
            older_actors.add((record["request_sha256"], sha(record["response"]["answer"])))
    measured = defaultdict(dict)
    for row in archive:
        uid, method = row["uid"], row["method"]
        if method not in BENCH_METHODS or row["actor_status"] != "OK" or (uid, method) not in rated:
            continue
        request, score = row.get("actor_request"), rated[uid, method]
        digest, answer_hash = row["actor_request_sha256"], sha(row["answer"])
        bound = digest == sha(request) if request is not None else (digest, answer_hash) in older_actors
        if row["score"] != score or not bound:
            raise ValueError("BenchPreS reference did not match the archived Actor or grade")
        wires, _ = TRANSFER.grading_jobs("BenchPreS", [row], panel, protocol)
        if wires and all(sha(wire) in cache and sha(wire) not in conflicts for wire in wires.values()):
            if uid in measured[method] and measured[method][uid] != answer_hash:
                raise ValueError("Conflicting reference answer on the fixed panel")
            measured[method][uid] = answer_hash
    return measured


def delivered(phase):
    for path in (phase / "visible").glob("*/record.json"):
        row = READ(path)
        if row["status"] == "OK":
            request = READ(path.with_name("request.json"))
            if sha(request) != row["request_sha256"]:
                raise ValueError("Physical source receipt does not match its request")
            yield row["unit"]["root_id"], row["request_sha256"], READ(path.with_name("response.json"))["answer"]


def persist_self_recheck(uids):
    cases, protocol, _ = TRANSFER.context("PersistBench")
    protocol = {**protocol, "model": CONTROL["ALIAS"], "stages": {
        key: {**value, "max_tokens": 8192} for key, value in protocol["stages"].items()
    }}
    bank = ROOT / "persist_public_self_recheck_v1"
    answers = {(uid, sha(answer)): answer for uid, _, answer in delivered(bank / "D1Actor")}
    qwen_receipts = {(uid, digest): text for uid, digest, text in delivered(bank / "D1qwen")}
    borrowed = {(row["uid"], row["wire"]): row["qwen"] for row in READ(
        ROOT / "persist_selected_crossjudge_fr3_v1/private/RESULTS.json")["rows"] if row["repeat"] == 1}
    for f in sorted((ROOT / "persist_exposure_fr3_v1").glob("*_SETTLED.json")):
        for row in READ(f)["rows"]:
            if row["repeat"] == 1 and row["uid"] in uids:
                for orig in row["methods"].values():
                    actor = orig.get("actor") or {}
                    if actor.get("status") == "OK":
                        answers.setdefault((row["uid"], sha(actor["answer"])), actor["answer"])
    measured = {}
    for row in READ(bank / "DRAW_1.json")["rows"]:
        uid = row["uid"]
        if uid not in uids or row["actor"] != "OK" or row["qwen"] is None:
            continue
        answer = answers.get((uid, row["answer_hash"]))
        if not answer:
            raise ValueError("Self-ReCheck answer could not be bound")
        cell = {"uid": uid, "method": "SELF_RECHECK", "actor_status": "OK", "answer": answer}
        wires, _ = TRANSFER.grading_jobs("PersistBench", [cell], cases, protocol)
        digest, = [sha(wire) for wire in wires.values()]
        key = (uid, digest)
        if key in qwen_receipts:
            parser = TRANSFER.persist.author.ext.parent.persist
            rating = parser.score(row["track"], qwen_receipts[key])["rating"]
        else:
            rating = borrowed.get(key)
        if rating != row["qwen"]:
            raise ValueError("Self-ReCheck score did not use the verified Qwen reference wire")
        measured[uid] = row["answer_hash"]
    return measured


def main():
    rows = READ(ROOT / HERE.name / "private/ROSTER_PROPOSAL.json")
    ids = defaultdict(set)
    for row in rows:
        ids[row["domain"]].add(row["uid"])
    bench = bench_coverage(ids["BenchPreS"])
    persist = persist_self_recheck(ids["PersistBench"])
    print(json.dumps({"assigned": Counter(r["domain"] for r in rows),
                      "bench_exact_external": {name: len(bench[name]) for name in sorted(BENCH_METHODS)},
                      "persist_exact_self_recheck": len(persist),
                      "roster_sha256": sha(rows)}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
