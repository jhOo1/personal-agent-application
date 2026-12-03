"""Strict same-deployment receipt replay. Unbound writer outputs stay unknown."""
from collections import Counter, defaultdict
from functools import lru_cache, partial
import hashlib
import json
from pathlib import Path
from runpy import run_path

import readers
PLAN = readers.PLAN
archive = run_path(str(PLAN/"replay.py"))
RUNS, read, rows, sha = (archive[k] for k in ("RUNS","read","rows","sha"))

HERE = Path(__file__).resolve().parent
UNKNOWN = "UNKNOWN_NO_ASSIGNED_WRITER"
TOKENS = ("prompt_tokens","completion_tokens","total_tokens")
METHOD = "GENERAL_ONE"


@lru_cache(maxsize=1)
def donor_index():
    # The previous writer-only study cited this exposed, first-draw comparator.
    # It is descriptive only. Never return its response to either execution arm.
    base = RUNS/"b2_direct_packet_v1"
    data = read(base/"private/SETTLED.json")
    assert data["freeze"] == read(HERE.parent/base.name/"REGISTRATION.json")["freeze"]
    physical = {(u["root_id"],u["method"]):base/"PacketWriter/visible"/sha(u)/"record.json"
                for rec in data["ledger"] if (u:=rec["unit"])["stage"] == "PacketWriter"}
    cache = read(RUNS/"b2_full_release_evaluation_v1/private/candidate_cache.json")
    result = {}
    for uid, method, donor, arm, digest in data["physical_origins"]["PacketWriter"]:
        if method == METHOD:
            stage = Path(cache[uid]["draws"]["1"]["PacketPreparation"])
            key = cache[uid]["input"],stage.parts[-2],digest
            assert key not in result
            result[key] = physical[donor,arm]
    assert len(result) == 216
    return result


def count_usage(counts, prefix, record):
    counts[prefix+"_calls"] += 1
    if record is None:
        counts[prefix+"_unbound_requests"] += 1
    else:
        counts[prefix+"_status_"+record["status"]] += 1
    usage = (record or {}).get("usage") or {}
    for key in TOKENS:
        numeric = usage.get(key)
        if type(numeric) is int and numeric >= 0:
            counts[prefix+"_known_"+key] += numeric
        else:
            counts[prefix+"_unknown_"+key+"_calls"] += 1


def simulate(fn, task, sources, use_t1, wires, records, paths):
    requested = {}
    assigned = {}
    def receipt(stage, wire):
        if stage in requested:
            raise ValueError("Duplicate stage in one deployment")
        if use_t1 and stage == "Writer":
            wire = {**wire,"temperature":1.0}
        requested[stage] = wire
        if wires.get(stage) != wire:
            if stage != "Writer":
                raise ValueError("Unexpected upstream request")
            assigned[stage] = None
            return {"status":UNKNOWN,"answer":None}  # Offline accounting only.
        assigned[stage] = record = records[stage]
        raw = read(paths[stage].with_name("response.json"))["answer"] if record["status"] == "OK" else None
        return {"status":record["status"],"answer":raw}
    result = fn(task,sources,receipt)
    return result, requested, assigned


def run():
    baseline = read(PLAN/"REPLAY.json")
    service = read(HERE.parent/"b2_full_release_evaluation_v1/REGISTRATION.json")["service"]
    schedules = {first:partial(readers.generate,first=first) for first in ("IPE","MLE")}
    groups = defaultdict(Counter)
    stages = defaultdict(Counter)
    totals = defaultdict(Counter)
    for panel,domain,input_digest,paths,delivery,t1 in rows():
        wires = {stage:read(p.with_name("request.json")) for stage,p in paths.items()}
        records = {stage:read(p) for stage,p in paths.items()}
        if any(r["reference_config_sha256"] != service or sha(wires[s]) != r["request_sha256"]
               for s,r in records.items()):
            raise ValueError("Reference service or receipt identity differs")
        route = json.loads(wires["ExtensionRoute"]["messages"][1]["content"])
        task,sources = route["task"],route["history"]
        assert sha([task,sources]) == input_digest
        old,orig,bound = simulate(readers.deferred.generate,task,sources,t1,wires,records,paths)
        assert all(rec is not None for rec in bound.values())
        if delivery:
            assert all(delivery[k] == old[k] for k in ("action","answer","status","lanes"))
        for first,fn in schedules.items():
            result,new,physical = simulate(fn,task,sources,t1,wires,records,paths)
            key = first,panel,domain
            counts = Counter(deployments=1)
            counts["base_delivery_"+old["status"]] += 1
            counts["candidate_delivery_"+result["status"]] += 1
            counts["transition_"+old["status"]+"_to_"+result["status"]] += 1
            counts["base_action_"+old["action"]] += 1
            counts["candidate_action_"+result["action"]] += 1
            assert result["lanes"] == old["lanes"]
            second = "MLE" if first == "IPE" else "IPE"
            if first in new:
                if second not in new:
                    reason = "first_failure" if result["action"] == "MISSING" else "first_accept"
                else:
                    reason = {"MISSING":"second_failure","KEEP":"second_accept","CLOSE":"both_close"}[result["action"]]
                counts["readers_"+reason] += 1
            if "Writer" in orig and "Writer" in new:
                same = orig["Writer"] == new["Writer"]
                counts["common_writer_same" if same else "common_writer_changed"] += 1
                if same:
                    assert result["answer"] == old["answer"] and result["status"] == old["status"]
                    counts["common_writer_same_successful_answers"] += int(result["status"] == "OK")
            elif "Writer" in new:
                counts["newly_reached_writer"] += 1
            elif "Writer" in orig:
                counts["lost_writer"] += 1
            else:
                counts["no_writer_either"] += 1
            reused = set(orig)&set(new)
            for s in reused-{"Writer"}:
                assert orig[s] == new[s] and old["statuses"][s] == result["statuses"][s]
            for s in set(orig)|set(new):
                per_stage = stages[first,s]
                buckets = []
                if s in orig:
                    buckets.append(("baseline",bound[s]))
                if s in new:
                    buckets.append(("candidate",physical[s]))
                if s in orig and (s not in new or orig[s]!=new[s]):
                    buckets.append(("skipped",bound[s]))
                if s in new and (s not in orig or orig[s]!=new[s]):
                    buckets.append(("added",physical[s]))
                for label,rec in buckets:
                    count_usage(counts,label,rec)
                    count_usage(per_stage,label,rec)
            if result["status"] == UNKNOWN:
                ref = donor_index().get((input_digest,paths["PacketPreparation"].parts[-2],sha(new["Writer"])))
                if ref is not None:
                    donor = read(ref)
                    assert (donor["reference_config_sha256"] == service
                            and donor["request_sha256"] == sha(new["Writer"])
                            and read(ref.with_name("request.json")) == new["Writer"])
                    count_usage(counts,"other_method_equal_writer",donor)
                else:
                    counts["no_comparator_binding_in_checked_first_draw_index"] += 1
            groups[key].update(counts)
            totals[first].update(counts)
    for (first,panel,domain), c in groups.items():
        old = baseline[f"{panel}/{domain}"]
        assert c["baseline_calls"] == old["candidate_calls"] and c["deployments"] == old["deployments"]
        assert c["base_delivery_OK"] == old["ok_deliveries"]
    for counts in totals.values():
        assert counts["deployments"] == 334 and counts["baseline_calls"] == 1525
        assert counts["baseline_calls"]+counts["added_calls"]-counts["skipped_calls"] == counts["candidate_calls"]
    dependencies = (PLAN/"deferred.py", PLAN/"replay.py", readers.deferred.BASE/"runtime_core.py",
                    readers.deferred.BASE/"generate.py", readers.deferred.BASE/"runtime_prompts.json")
    return {"baseline":"deferred plan with both readers", "new_cloud_calls":0,
            "dependency_sha256":{str(p.relative_to(PLAN.parent)):hashlib.sha256(p.read_bytes()).hexdigest()
                                 for p in dependencies},
            "counts_by_first_reader":dict(totals),
            "stages":{"/".join(k):v for k,v in sorted(stages.items())},
            "groups":{"/".join(k):v for k,v in sorted(groups.items())}}


if __name__ == "__main__":
    print(json.dumps(run(),ensure_ascii=False,sort_keys=True,indent=2))
