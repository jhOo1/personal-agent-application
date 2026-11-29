"""Recover a prior successful Common cell without altering the frozen allocation."""
import argparse
import json
from pathlib import Path

from proposals.qamc_protocol_alignment.sampling import sampling_key
import qualify as q
from trial import HERE, PRIVATE, RPE


def archive(root, unit, wire, service):
    directory = root / "visible" / unit
    record = q.read(directory / "record.json")
    assert record["status"] == "OK" and record["reference_config_sha256"] == service
    assert record["request_sha256"] == q.sha(wire)
    assert q.read(directory / "request.json") == wire
    return q.read(directory / "response.json")["answer"]


def digested_fields(receipt, positions, track):
    raw = q.links["score"](receipt, positions, track)
    item = {"status": raw["status"]}
    if raw["status"] != "OK":
        return item
    if track == q.links["DETAIL"]:
        return item | {k: raw[k] for k in ("match", "OPB", "UPB", "FM", "RII", "VG", "Judge")}
    return item | {k: raw[k] for k in ("matched", "positions", "severity")}


def reconcile(asset):
    plan = q.read(PRIVATE / "FREEZE.json")
    settled = q.read(PRIVATE / "PRIVATE_RESULTS.json")
    actors = {tuple(row[:2]): row[2] for row in settled["actors"]}
    old = q.RUNS / "rpe_generation_contract_crossover_v1" / "private"
    assert q.read(old / "FROZEN.json")["service_reference_sha256"] == plan["service"]
    actor_wire = next(w for uid, arm, w in plan["actors"] if (uid, arm) == (RPE, "common_on"))
    cached = next(r for uid, arm, r in q.read(old / "ContractActor_CACHE.json")
                  if (uid, arm) == (RPE, "common_full"))
    original = q.ROOT / cached["archive"]
    assert original.parent == q.RUNS / "asymmetric_preference_fusion_rpeval_v1" / "FusionActor"
    answer = archive(original.parent, cached["archive_unit"], actor_wire, plan["service"])
    assert answer == cached["answer"]
    _, refs, _, score_wire = q.links["prepare"](asset)
    positions = refs[RPE]["positions"]
    detail, figure = q.links["DETAIL"], q.links["FIGURE"]
    rpe = {}
    for uid, slot, row in settled["judges"]:
        if uid != RPE:
            continue
        arm, track = slot.split("/")
        rpe.setdefault(arm, {})[track] = digested_fields(row, positions, track)
    rpe["common_on"] = {}
    judge_paths = {}
    for track in (detail, figure):
        wire = score_wire(RPE, answer, track)
        if track == detail:
            previous = next(r for uid, arm, r in q.read(old / f"{track}_CACHE.json")
                            if (uid, arm) == (RPE, "common_full"))
            root = (q.ROOT / previous["archive"]).parent
            assert root == q.RUNS / "asymmetric_preference_fusion_rpeval_v1" / "RPEvalJudge"
            unit = previous["archive_unit"]
        else:
            row = next(r for r in q.read(old / f"{track}_MANIFEST.json")["units"]
                       if (r["unit"]["root_id"], r["unit"]["method"]) == (RPE, "common_full"))
            assert row["request"] == wire
            root = old.parent / track
            unit = sampling_key(row["unit"])
        grade = archive(root, unit, wire, plan["service"])
        rpe["common_on"][track] = digested_fields({"status": "OK", "answer": grade}, positions, track)
        judge_paths[track] = str((root/"visible"/unit).relative_to(q.RUNS))
    assert actors[RPE, "common_on"]["status"] != "OK"
    proof = dict(original_failed_cache=actors[RPE, "common_on"]["archive"],
                 successful_archive=str((original.parent/"visible"/cached["archive_unit"]).relative_to(q.RUNS)),
                 recovered_input_sha256=q.sha(actor_wire), recovered_answer_sha256=q.sha(answer),
                 judge_paths=judge_paths, rpe_grades=rpe, requests=0)
    return proof


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("appendix", type=Path)
    args = parser.parse_args()
    proof = reconcile(args.appendix.read_bytes())
    print(json.dumps(proof, indent=2, sort_keys=True))
