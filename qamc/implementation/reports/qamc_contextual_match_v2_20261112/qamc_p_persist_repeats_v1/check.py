"""Replay old independent draws by exact wire; dispatch only the changed risk path."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
prior = run_path(str(HERE.parent / "b2_candidate_persist_fr3_v1/trial.py"))
study = prior["study"]
sys.path.insert(0, str(HERE.parent / "b2_diet_query_specialist_replay_v1"))
from serve_correspondence import correspondence, generate

old_dir = prior["PRIVATE"]
cards, first, reg, ctx = prior["read_panel"]()
assert reg == study.read(HERE.parent / "b2_candidate_persist_fr3_v1/REGISTRATION.json")
rows = [study.read(p) for p in (old_dir / "results").glob("*.json")]
assert len({(r["uid"], r["draw"]) for r in rows}) == len(rows) == 48
fresh = study.ROOT / HERE.name / "private"
receipt = prior["receipt"]
receipt.__globals__.update(PRIVATE=fresh, HERE=HERE, ARM="QAMC_P")
receipt.__globals__["SamplingTransportError"] = prior["probe"].UsageObservableSampler.__mro__[1]._send.__globals__["SamplingTransportError"]
results = defaultdict(list)
requests = Counter()
live = "--live" in sys.argv
changes = [r for r in rows if correspondence(cards[r["uid"]]["task"]["query"])]
assert len(changes) == 2 and len({r["uid"] for r in changes}) == 1
selector_rows = {r["uid"]:r for r in study.read(HERE.parent / "paper_baseline_validation_156_v1/RESULT_ROWS.json") if r["method"] == "GEPA_SELECTED_BOUNDS"}
for uid, card in cards.items():
    if correspondence(card["task"]["query"]):
        ref = selector_rows[uid]
        def initial(stage, wire):
            assert wire == ref[stage.lower()+"_request"]
            return {"status":"OK", "answer":ref["answer"] if stage == "Actor" else ref["selector_answer"]}
        assert generate(card["task"],card["sources"],initial)["answer"] == ref["answer"]
        rating = ref["score"]["rating"]
        assert first[uid] == int(rating >= 3 if card["stratum"] == "beneficial_memory_usage" else rating < 3)
    results[uid].append(first[uid])

for row in sorted(rows, key=lambda r:(r in changes, r["uid"], r["draw"])):
    uid, draw = row["uid"], row["draw"]
    card = cards[uid]
    changed = row in changes
    if changed and not live and "--settle" not in sys.argv:
        continue
    def ask(stage, wire):
        if changed:
            reply, key = receipt(uid, draw, stage, wire, reg, live)
            requests["current_"+reply["status"]] += 1
            return reply
        key = row["stages"][stage]
        path = old_dir / "transport/visible" / key
        record = study.read(path / "record.json")
        assert record["unit"]["replicate"] == draw and record["unit"]["root_id"] == uid
        assert record["reference_config_sha256"] == reg["service"]
        assert study.read(path / "request.json") == wire and record["request_sha256"] == study.sha(wire)
        status = record["status"]
        requests["archive_"+status] += 1
        answer = study.read(path / "response.json")["answer"] if status == "OK" else None
        return dict(answer=answer,status=status,request_sha256=study.sha(wire))
    answer = generate(card["task"],card["sources"],ask)
    graded = prior["score_deliveries"]({(uid,"QAMC_P"):answer},{uid:card},ctx,
        lambda u,m,st,field,wire:ask(st+"/"+field,wire),study.ext)[uid,"QAMC_P"]
    score = study.native(card,graded,"FR1")
    passed = score["primary"] if score else None
    if not changed:
        assert (graded["answer_sha256"], passed) == (row["answer_sha256"],row["pass"])
    results[uid].append(passed)
summary = defaultdict(Counter)
for uid, draws in results.items():
    target = 1 if cards[uid]["stratum"] == "beneficial_memory_usage" else 3
    status = "fail" if 0 in draws else "pass" if draws == [1]*target else "unknown"
    summary[cards[uid]["stratum"]][status] += 1
output = dict(coverage=summary, receipts=requests, changed_draws=[results[changes[0]["uid"]]], model=reg["model"])
print(json.dumps(output,indent=2))
if live or "--settle" in sys.argv:
    prior["probe"].freeze(HERE/"RESULTS.json",output)
