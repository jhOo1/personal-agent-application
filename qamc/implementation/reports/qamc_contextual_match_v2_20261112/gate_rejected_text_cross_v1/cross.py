from collections import Counter, defaultdict
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from runpy import run_path
import sys

from wide_development import READ, ROOT, ext, sha

HERE = Path(__file__).resolve().parent
RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
BASE = HERE.parent
NOTE = "\n\nThe rejected_records field lists memories the selector rejected for this task. Do not use them in your response."


def prepare():
    roster = READ(ROOT / "b2_direct_packet_v1/private/FROZEN.json")
    assert sha(roster) == READ(BASE / "b2_direct_packet_v1/REGISTRATION.json")["freeze"]
    assert roster["service"] == ext.PROBE.read_reference()[1]
    groups = defaultdict(list)
    jobs = {}
    for row in READ(BASE / "paper_baseline_validation_156_v1/RESULT_ROWS.json"):
        uid = row["uid"]
        c = roster["cards"].get(uid)
        if not c or c["domain"] not in ("BenchPreS","PersistBench") or row["method"] != "GEPA_SELECTED_BOUNDS" or row["actor_status"] != "OK":
            continue
        task, sources = c["task"], c["sources"]
        accepted = row["view"]["source_evidence"]
        texts = {s["memory_id"]: s["text"] for s in sources}
        if len(set(texts.values())) != len(sources) or any(texts[s["memory_id"]] != s["text"] for s in accepted):
            continue
        accepted_ids = {s["memory_id"] for s in accepted}
        rejected = [s for s in sources if s["memory_id"] not in accepted_ids]
        if not rejected:
            continue
        wire = row["actor_request"]
        assert sha(wire) == row["actor_request_sha256"] and wire["model"] == "qwen3.8-flash"
        payload = json.loads(wire["messages"][1]["content"])
        assert payload["query"] == task["query"] and payload["fixed_facts"] == task["facts"]
        assert all(s["text"] not in wire["messages"][0]["content"] for s in rejected)
        arms = {}
        for arm in ("hidden","visible"):
            w = deepcopy(wire)
            w["messages"][0]["content"] += NOTE
            records = [dict(memory_id=s["memory_id"], text=s["text"] if arm=="visible" else None) for s in rejected]
            w["messages"][1]["content"] = json.dumps(dict(payload, rejected_records=records), ensure_ascii=False)
            arms[arm] = w
        group = c["group"] if c["domain"] == "BenchPreS" else c["stratum"]
        groups[c["domain"],group].append(uid)
        jobs[uid] = dict(wires=arms, accepted=accepted)
    selected = [u for (domain,_), ids in sorted(groups.items()) for u in
                sorted(ids,key=lambda s:hashlib.sha256(s.encode()).hexdigest())[:1 if domain=="BenchPreS" else 3]]
    counts = Counter(roster["cards"][u]["domain"] for u in selected)
    return dict(service=roster["service"], roster=sha(roster), files={f:sha((HERE/f).read_bytes()) for f in ("cross.py","PROTOCOL.md","run.sh")},
                jobs={u:jobs[u] for u in selected}, counts=counts,
                limits=dict(CrossWriter=2*len(selected),BenchAttrs=12*counts["BenchPreS"],PersistNative=2*counts["PersistBench"]))


def run(pin):
    cards = READ(ROOT / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    dispatcher = run_path(str(BASE/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
    dispatcher.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    engine = dispatcher(pin)
    jobs = {(u,a):w for u,j in pin["jobs"].items() for a,w in j["wires"].items()}
    rows = []
    for (u,a),r in engine.stage("CrossWriter",jobs,score=True).items():
        packet = dict(history=pin["jobs"][u]["accepted"],uses={})
        rows.append(ext.SHARED["make_target"](cards[u],a,r,jobs[u,a],packet,a))
    for domain in ("BenchPreS","PersistBench"):
        ext.score_transfer([r for r in rows if r["actor_status"]=="OK"],domain,engine)
    ext.PROBE.freeze(PRIVATE/"SETTLED.json",dict(freeze=sha(pin),rows=rows,ledger=engine.ledger,dispatch=engine.stats))


if __name__=="__main__":
    action=sys.argv[1]
    pin=prepare()
    PRIVATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    with ext.PROBE.runner_lock(RUN/"runner.lock"):
        if action=="freeze":
            ext.PROBE.freeze(PRIVATE/"FROZEN.json",pin)
        elif action=="run" and pin==READ(PRIVATE/"FROZEN.json"):
            if not (PRIVATE/"SETTLED.json").exists():
                run(pin)
        else:
            raise ValueError("Unexpected action or changed registration")
    print(json.dumps(dict(freeze=sha(pin),counts=pin["counts"],limits=pin["limits"])))
