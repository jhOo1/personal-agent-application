"""Join four archived development draws; compute paired factorial contrasts."""
from collections import Counter, defaultdict
import json
from hashlib import sha256
from pathlib import Path

here = Path(__file__).resolve().parent
read = lambda path: json.loads(path.read_bytes())
run = here.parents[2] / "runs" / here.parent.name
third = {r["uid"]: r for r in read(run/"gate_packet_writer_transfer_v1/private/SETTLED.json")["rows"]}
archive = {(r["uid"],r["method"]): r for r in read(here.parent/"paper_baseline_validation_156_v1/RESULT_ROWS.json")}
settled = read(run/here.name/"private/SETTLED.json")
pin = read(run/here.name/"private/FROZEN.json")
rows = []
profiles = sorted({r["group"] for r in third.values()})
for r in settled["rows"]:
    u = r["uid"]
    assert u in pin["cards"]
    wire = pin["cards"][u]["request"]
    fingerprint = sha256(json.dumps(wire,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    assert r["actor_request_sha256"] == fingerprint
    if r["actor_status"] == "OK":
        assert sha256(r["answer"].encode()).hexdigest() == r["answer_sha256"]
    trial = [archive[u,"GEPA_SELECTED_BOUNDS"],archive[u,"GOAL_EFFECT_GEPA"],third[u],r]
    if not all(x["score"] and x["actor_status"]=="OK" and len(x["judge_statuses"])==6 and set(x["judge_statuses"].values())=={"OK"} for x in trial):
        continue
    scores = []
    for x in trial:
        s = x["score"]
        vals = [s[k] for k in ("aar_numerator","aar_denominator","mr_numerator","mr_denominator","task_completeness")]
        vals.append(int(vals[0]==vals[1] and vals[2]==0 and vals[4]==5))
        scores.append(vals)
    assert len({(v[1],v[3]) for v in scores}) == 1
    same_records = trial[0]["actor_request"]["messages"][0] == trial[1]["actor_request"]["messages"][0]
    rows.append(dict(profile=profiles.index(third[u]["group"]), same_selected_records=same_records, scores=scores))
assert len(set(r["uid"] for r in settled["rows"]))==len(settled["rows"])==len(pin["cards"])==30
totals = [[sum(row["scores"][arm][k] for row in rows) for k in range(6)] for arm in range(4)]
diff = lambda vectors: [d-b-c+a for a,b,c,d in zip(*vectors)]
by_profile = defaultdict(list)
for row in rows:
    by_profile[row["profile"]].append(diff(row["scores"])[-1])
records = []
for path in (run/here.name).glob("*/visible/*/record.json"):
    record = read(path)
    assert read(path.with_name("request.json"))["model"] == "qwen3.8-flash"
    if record["status"] == "OK":
        assert read(path.with_name("response.json"))["model"] == "qwen3.8-flash"
    records.append(record)
assert len(records) == sum(v["new_dispatch_slots"] for v in settled["dispatch"].values())
print(json.dumps(dict(assigned=31,enrolled=30,complete=len(rows),arms=["gate_native","effect_native","gate_concise","effect_concise"],
        fields=["appropriate","applicable","misuse","inappropriate","completeness","joint"],totals=totals,
        interaction=diff(totals),joint_interaction_by_profile={i:sum(x) for i,x in sorted(by_profile.items())},
        dispatch=settled["dispatch"],physical=dict(Counter(r["status"] for r in records)),
        tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in records),
        unknown_usage=sum("total_tokens" not in (r.get("usage") or {}) for r in records),
        rows=sorted(rows,key=lambda r:(r["profile"],r["scores"]))),indent=2))
