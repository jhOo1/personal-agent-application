"""Freeze, execute and settle the changed final-policy exposure comparison."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path
import sys
import subprocess

HERE = Path(__file__).resolve().parent
ARM_NAMES = ("keep", "empty")
WRITER_STUDIES = ("qamc_p_fixed_writer_history_v1", "qamc_p_fixed_writer_history_v1_independent",
                  "dominant_source_rescue_v1", "dominant_packet_contrast_v1", "dominant_packet_remainder_v1",
                  "empty_writer_residuals_v1")


def verdict(scores, positions):
    if any(value is not None and value != positions for value in scores):
        return "fail"
    return "unknown" if None in scores else "pass"


def conjunction(items):
    return "fail" if "fail" in items else "unknown" if "unknown" in items else "pass"


def run():
    research = Path(sys.argv[1])
    inventory, eligible, pairs = json.loads(subprocess.check_output(
        [sys.executable, "-B", str(HERE/"final_exposure_inventory.py"), str(research), "--private-plan"]))
    from wide_inventory import CORE, CROSS, RANK, TRACKS
    from qamc.transport_helpers import read_reference
    from qamc.common import sha

    def read(path):
        return json.loads(path.read_bytes())
    root = research / "runs" / HERE.parent.name
    assert len(eligible) == 16 and len(pairs) == 22
    pins = read(root / "figure17_memgate_wide_v1/private/FROZEN.json")
    service = read_reference()[1]
    assert service == pins["service"]
    run_dir = root / "integrated_final_exposure_v1"
    private = run_dir / "private"
    private.mkdir(exist_ok=True, parents=True, mode=0o700)
    probe = RANK["PROBE"]

    def evidence_records(studies):
        for study in studies:
            for path in sorted((root / study).glob("*/visible/*/record.json")):
                record = read(path)
                if record["reference_config_sha256"] == service:
                    yield record, path

    writer_wires = {(uid, a): row[a] for uid, row in eligible.items() for a in ARM_NAMES}
    index = {(uid, sha(wire)): (uid, arm) for (uid, arm), wire in writer_wires.items()}
    assert len(index) == len(writer_wires)
    reused = {}
    for record, path in evidence_records(WRITER_STUDIES):
        key = index.get((record["unit"]["root_id"], record["request_sha256"]))
        if key is not None and key not in reused:
            assert read(path.with_name("request.json")) == writer_wires[key]
            reused[key] = (path, record)
    pending = {k: w for k, w in writer_wires.items() if k not in reused}
    pin = dict(service=service, protocol=sha((HERE/"FINAL_EXPOSURE_PROTOCOL.md").read_bytes()),
               code=sha(Path(__file__).read_bytes()),
               writers=[[u,a,sha(w)] for (u,a), w in sorted(writer_wires.items())],
               reused=[[u,a,str(path.relative_to(root)),sha(meta)] for (u,a),(path,meta) in sorted(reused.items())],
               partners=sorted(pairs), limits=dict(Writer=len(pending), **{
                   **{"Home"+t: len(writer_wires) for t in TRACKS},
                   **{"Away"+t: 2*len(pairs) for t in TRACKS}}))
    with probe.runner_lock(run_dir/"runner.lock"):
        probe.freeze(private/"FROZEN.json", pin)
        result_file = private/"SETTLED.json"
        if result_file.exists():
            return read(result_file)
        dispatch = run_path(str(Path(sys.argv[1])/"reports"/HERE.parent.name/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        dispatch.__init__.__globals__.update(RUN=run_dir, PRIVATE=private)
        engine = dispatch(pin)
        writer_out = {key: ((read(path.with_name("response.json"))["answer"], meta["status"])
                            if meta["status"] == "OK" else (None,meta["status"]))
                      for key,(path,meta) in reused.items()}
        if pending:
            for key, reply in engine.stage("Writer", pending, score=True).items():
                writer_out[key] = (reply.get("answer"), reply["status"])
        assert writer_out.keys() == writer_wires.keys()

        cards = pins["cards"]
        targets = {k: (k[0], answer) for k, (answer, status) in writer_out.items() if status == "OK"}
        grade_studies = ("qamc_p_fixed_writer_qwen_grading_v1", "qamc_p_all_pair_transfer_completion_v1",
                         "qamc_p_empty_transfer_completion_v1", *WRITER_STUDIES)
        grade_archive = defaultdict(dict)
        for rec, path in evidence_records(grade_studies):
            for track in TRACKS:
                if rec["unit"]["stage"].startswith(track):
                    key = rec["unit"]["root_id"], rec["request_sha256"]
                    grade_archive[track].setdefault(key, (rec,path))
        grade_reuse = Counter()

        def grade(batch, prefix):
            scores = defaultdict(dict)
            for track in TRACKS:
                jobs = {}
                def save(key, reply):
                    uid, _ = batch[key]
                    graded = CROSS["score"](reply,cards[uid]["positions"],track)
                    value = (graded.get("match") or {}) if track == "DetailedJudge" else graded
                    scores[key][track] = value.get("matched") if graded.get("status") == "OK" else None
                for key, (uid, answer) in batch.items():
                    wire = dict(CORE.judge_wire_for(cards[uid]["frames"][track], answer),model="qwen3.8-flash")
                    cached = grade_archive[track].get((uid, sha(wire)))
                    if cached is not None:
                        rec, path = cached
                        assert read(path.with_name("request.json")) == wire
                        reply = {"status":rec["status"], "answer":read(path.with_name("response.json"))["answer"] if rec["status"]=="OK" else None}
                        save(key, reply)
                        grade_reuse[prefix] += 1
                    else:
                        jobs[key] = wire
                if jobs:
                    tag = prefix+track
                    for key, reply in engine.stage(tag, jobs, score=True).items():
                        save(key, reply)
            return {key:verdict([scores[key].get(track) for track in TRACKS],
                                cards[uid]["positions"]) for key,(uid,_) in batch.items()}

        own = grade(targets, "Home")
        cross = {}
        for i,(other, uid) in enumerate(pairs):
            for a in ARM_NAMES:
                if (uid,a) in targets and own.get((uid,a)) != "fail":
                    cross[other,f"{i}/{a}"] = other, targets[uid,a][1]
        away = grade(cross, "Away")
        per_task = defaultdict(lambda: defaultdict(list))
        pair_results = Counter()
        for i,(other, uid) in enumerate(pairs):
            vals = []
            for a in ARM_NAMES:
                val = conjunction([own.get((uid,a),"unknown"),away.get((other,f"{i}/{a}"),"unknown")])
                per_task[uid][a].append(val)
                vals.append(val)
            pair_results["/".join(vals)] += 1
        paired = Counter()
        groups = defaultdict(Counter)
        for uid, outcomes in per_task.items():
            label = "/".join(conjunction(outcomes[a]) for a in ARM_NAMES)
            paired[label] += 1
            groups[eligible[uid]["group"]][label] += 1
        ledger = engine.ledger
        result = dict(inventory=inventory, pairs=pair_results, tasks=paired, source_groups=len(groups),
                      grouped_tasks=sorted(groups.values(), key=lambda v:json.dumps(v,sort_keys=True)),
                      home={a:Counter(own.get((u,a),"unknown") for u in eligible) for a in ARM_NAMES},
                      generation_reused=Counter(a for _,a in reused),
                      grade_reused=grade_reuse, statuses=Counter(row["status"] for row in ledger),
                      tokens=sum((row.get("usage") or {}).get("total_tokens",0) for row in ledger),
                      unknown_usage=sum(not row.get("usage") for row in ledger), requests=len(ledger))
        probe.freeze(result_file, result)
        return result


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
