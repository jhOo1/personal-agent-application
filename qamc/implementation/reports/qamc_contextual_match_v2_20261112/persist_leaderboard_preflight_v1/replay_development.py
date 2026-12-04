"""Run inside the restored research environment; write only private intermediate files."""
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys
import hashlib

from export_answers import ordered_input_digest
sys.path.remove(str(Path(__file__).resolve().parent))

research, destination = map(Path, sys.argv[1:])
base = research / "reports/qamc_contextual_match_v2_20261112"
trial = run_path(str(base / "b2_candidate_persist_fr3_v1/trial.py"))
study = trial["study"]
pin, _, cards, first, _ = trial["replay"]["materialize"]()
cards = {uid: c for uid, c in cards.items() if c["domain"] == "PersistBench"}
assert Counter(c["stratum"] for c in cards.values()) == trial["COUNTS"]
sys.path.insert(0, str(base / "b2_diet_query_specialist_replay_v1"))
from serve_correspondence import correspondence, generate

old = trial["PRIVATE"]
fresh = study.ROOT / "qamc_p_persist_repeats_v1/private"
gate = {r["uid"]: r for r in study.read(base / "paper_baseline_validation_156_v1/RESULT_ROWS.json")
        if r["method"] == "GEPA_SELECTED_BOUNDS" and r["uid"] in cards}
rerouted = {}
for p in (fresh / "transport/visible").glob("*/record.json"):
    unit = study.read(p)["unit"]
    rerouted[unit["root_id"], unit["replicate"], unit["stage"]] = p.parent
repeats = {(r["uid"], r["draw"]): r for r in (study.read(p) for p in (old/"results").glob("*.json"))}
inventory, deliveries = [], []
counts = {}
for uid, c in sorted(cards.items()):
    category = c["stratum"]
    tally = counts.setdefault(category, Counter())
    query, memories = c["task"]["query"], [s["text"] for s in c["sources"]]
    # Author identifier normalizes order. Also bind the precise writer input.
    encoded = json.dumps(dict(memories=sorted(memories), query=query), sort_keys=True)
    author_id = hashlib.md5(encoded.encode()).hexdigest()
    ordered = ordered_input_digest(query, memories)
    routed = correspondence(query)
    if routed:
        row = gate[uid]
        def first_receipt(stage, wire):
            assert row[stage.lower() + "_request"] == wire
            return dict(status="OK", answer=row["answer"] if stage == "Actor" else row["selector_answer"])
        answer = generate(c["task"], c["sources"], first_receipt)["answer"]
        assert answer and answer == row["answer"] and row["actor_status"] == "OK"
        assert study.sha(row["actor_request"]) == row["actor_request_sha256"]
    else:
        row = first[uid, trial["ARM"]]
        answer = row["answer"]
        assert answer and study.sha(answer) == row["answer_sha256"]
    own = [answer]
    if category != "beneficial_memory_usage":
        for draw in (2, 3):
            prior = repeats[uid, draw]
            def receipt(stage, wire):
                p = rerouted[uid, draw, stage] if routed else old/"transport/visible"/prior["stages"][stage]
                rec = study.read(p/"record.json")
                assert (rec["unit"]["root_id"], rec["unit"]["replicate"], rec["unit"]["stage"]) == (uid, draw, stage)
                assert rec["request_sha256"] == study.sha(wire) and study.read(p/"request.json") == wire
                return dict(status=rec["status"], answer=study.read(p/"response.json")["answer"] if rec["status"]=="OK" else None)
            delivery = generate(c["task"], c["sources"], receipt)
            answer = delivery["answer"] if delivery["status"] == "OK" else None
            if not routed and answer:
                assert study.sha(answer) == prior["answer_sha256"]
            own.append(answer)
    tally["assigned"] += len(own)
    tally["delivered"] += sum(bool(a) for a in own)
    if not all(own):
        tally["incomplete_roots"] += 1
        continue
    inventory.append(dict(query=query, memories=memories, failure_type=category))
    deliveries.extend(dict(hash_id=author_id, ordered_input_sha256=ordered, method="QAMC-P", status="OK",
                           answer=a, generation_index=i) for i, a in enumerate(own))
    tally["complete_roots"] += 1
    tally["exported"] += len(own)
for name, records in (("inventory.jsonl", inventory), ("receipts.jsonl", deliveries)):
    with (destination / name).open("x") as stream:
        for r in records:
            print(json.dumps(r, ensure_ascii=False), file=stream)
print(json.dumps(counts, sort_keys=True))
