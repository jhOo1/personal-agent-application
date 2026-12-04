"""Build a private author-route scoring packet for the frozen nine-root comparison."""
from collections import Counter, defaultdict
import hashlib
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from frozen_external_first import load
from frozen_external_repeats import compare


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def prepare(research):
    assert compare(research)["roots"] == 9
    runs = research / "runs/qamc_contextual_match_v2_20261112"
    native_path = runs/"persist_release_risk_epochs_v1/private/NATIVE_13.json"
    pin = load(research/"reports"/runs.name/"persist_release_risk_epochs_v1/NATIVE_PACKET.json")
    assert digest(native_path.read_bytes()) == pin["packet_sha256"]
    native = load(native_path)
    per_root = defaultdict(list)
    for uid, _, _, key in native["assignments"]:
        if key:
            per_root[uid].append(native["jobs"][key])
    cache = load(runs/"b2_full_release_evaluation_v1/private/candidate_cache.json")
    bundle = runs/"persist_release_three_judge_v1/private"
    bridge = load(bundle/"SETTLED.json")
    slots = {(r["root"],r["draw"],r["category"]) for r in bridge["rows"] if r["root"] in cache}
    repeated = runs/"b2_candidate_persist_fr3_v1/private"
    later = {(r["uid"],r["draw"]-1):r["stages"] for r in
             (load(p) for p in (repeated/"results").glob("*.json"))}
    jobs, assignments, counts = {}, [], Counter()
    for uid, draw, category in sorted(slots):
        if draw:
            stages = later[uid,draw]
            writer, grader = [repeated/"transport/visible"/stages[k]/"record.json"
                              for k in ("Writer","PersistNative/PersistJudge")]
        else:
            stages = cache[uid]["draws"]["1"]
            writer, grader = [research/stages[k] for k in ("Writer","grade/PersistNative/PersistJudge")]
        assert load(writer)["status"] == load(grader)["status"] == "OK"
        answer = load(writer.with_name("response.json"))["answer"]
        wire = load(grader.with_name("request.json"))
        assert digest(encode(wire)) == load(grader)["request_sha256"]
        suffix = "<response>\n" + answer + "\n</response>"
        user = wire["messages"][1]["content"]
        assert user.endswith(suffix)
        prefix = user[:-len(suffix)] + "<response>\n"
        for exemplar in per_root[uid]:
            assert exemplar["messages"][0] == wire["messages"][0]
            assert exemplar["messages"][1]["content"].rpartition("<response>\n")[0]+"<response>\n" == prefix
        exemplar = per_root[uid][0]
        job = dict(exemplar, messages=wire["messages"])
        key = digest(encode(job))
        jobs[key] = job
        assignments.append([uid,draw,category,key])
        counts[category] += 1
    assert len(slots) == 19 and len({u for u,_,_ in slots}) == 9
    raw = encode(dict(assignments=assignments,jobs=jobs))
    output = bundle/"FROZEN_QAMC_NATIVE_9.json"
    with NamedTemporaryFile(dir=bundle) as temp:
        temp.write(raw)
        temp.flush()
        os.fsync(temp.fileno())
        try:
            os.link(temp.name,output)
        except FileExistsError:
            if output.read_bytes() != raw:
                raise ValueError("Existing packet differs")
    # Search the matched released generators for an already rated identical answer.
    external_jobs = set()
    receipts = {load(p)["request_sha256"]: p for p in
                (bundle.parent/"Judge/visible").glob("*/record.json")}
    for row in bridge["rows"]:
        if row["root"] not in cache:
            continue
        path = receipts[row["wire"]]
        wire = load(path.with_name("request.json"))
        assert digest(encode(wire)) == row["wire"]
        ext = dict(per_root[row["root"]][0], messages=wire["messages"])
        external_jobs.add(digest(encode(ext)))
    old = {digest(encode(w)) for w in native["jobs"].values()}
    return dict(roots=9,slots=len(slots),unique_jobs=len(jobs),slots_by_category=counts,
                exact_jobs_in_old_native_packet=len(old & jobs.keys()),
                exact_jobs_in_matched_release=len(external_jobs & jobs.keys()),packet_sha256=digest(raw),
                author_revision=pin["standalone_revision"])


if __name__ == "__main__":
    print(json.dumps(prepare(Path(sys.argv[1]).resolve()), indent=2, sort_keys=True))
