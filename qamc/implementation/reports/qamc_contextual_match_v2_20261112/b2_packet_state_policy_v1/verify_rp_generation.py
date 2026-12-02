"""Replay the archived three-stage RP comparator on the locked development roster."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
RP = "RPR_PAPER_FULL"
RP_SERVICE = "ff5a047b2917387a41829b5f9e4fbcfe410cf25470af62a5e9b1e691142fdb5c"
FORMAL = "f2affe8174cbba51e2494f0e4c34e8e8ea47b7253f8681fabb1c633275cc03fd"
INHERITED = "179fb39d30ca629c69c27c9b0183fa3f818993913e0e6a13110ee47358547916"


def physical(s, folder, entry, wire, roster):
    unit = entry["unit"]
    origin = entry["origin"]
    if origin == "EXACT_HISTORICAL_IMPORT":
        ref = entry["cache_lineage"]["chosen"]
        request = Path(ref["request_path"])
        assert request.name == "request.json" and Path(ref["response_path"]) == request.with_name("response.json")
        path = (REPO / request).resolve().with_name("record.json")
    else:
        assert origin in {"CURRENT_STAGE", "CURRENT_EXACT_WIRE_REUSE"}
        donor = entry.get("reused_unit", unit)
        if donor["root_id"] not in roster:
            return None, "donor_outside_roster"
        assert entry["sample_key"] == s.sha(donor)
        path = folder / "execution/visible" / entry["sample_key"] / "record.json"
    relative = path.relative_to(REPO / "runs")
    if any(term in part.lower() for part in relative.parts for term in s.BLOCK):
        return None, "restricted_path_unopened"
    # Inspect sample identity before accessing the historical donor request or answer.
    meta = s.read(path)
    if meta["unit"]["root_id"] not in roster:
        return None, "donor_outside_roster"
    reply = s.receipt(str(path), wire, RP_SERVICE)
    assert reply["status"] == "OK" and reply["answer"] == entry["response"]["answer"]
    return path, "verified"


def main():
    if not __debug__:
        raise RuntimeError("Verification requires Python assertions enabled")
    if not os.environ.get("QAMC_GENERATOR_REPLAY"):
        launcher = HERE.parent / "b2_rpe_released_memadapter_v1/trial.sh"
        marker = 'script="$1/released_comparison.py"'
        assert launcher.read_text().count(marker) == 1
        os.environ["QAMC_GENERATOR_REPLAY"] = str(Path(__file__).resolve())
        os.execvp("bash", ["bash", "-c", launcher.read_text().replace(marker, 'script="$QAMC_GENERATOR_REPLAY"'), str(launcher)])
    sys.path[:0] = [str(REPO), str(REPO / "scripts"), str(REPO / "src")]
    from qamc.common import parse_object
    from qamc.pa.core import Memory, PublicTask
    from proposals.qamc_rpr_cross_benchmark.core import estimator_requests, generator_request

    with redirect_stdout(StringIO()) as output:
        run = run_path(str(HERE / "candidate_cost.py"))
    assert json.loads(output.getvalue()) == json.loads((HERE / "CANDIDATE_COST.json").read_bytes())
    from rp_generator import generate
    from terminal_appendix import references

    s, roster, candidate = run["s"], run["rpe"], run["candidate"]
    refs, _ = references(roster, run["service"])
    rows = run_path(str(HERE.parent / "b2_rpe_author_aggregate_v1/replay.py"))["original_rows"](roster)
    prompts = {name:(REPO / "proposals/qamc_rpreasoner_paper" / (name + ".md")).read_text()
               for name in ("mle", "ipe", "generator")}
    origins, physical_counts, waves = Counter(), Counter(), Counter()
    matched = {candidate:defaultdict(list), RP:defaultdict(list)}
    complete, paired = [], []
    for uid, card in roster.items():
        row = rows[uid]
        task = card["task"]
        public = PublicTask(uid, task["query"], tuple(Memory(m["memory_id"], m["text"]) for m in card["sources"]),
                            task["current_context"], tuple(task["facts"]))
        inherited = row["generation_origin"] == "EXACT_FIXED_LEGACY_TRAJECTORY"
        folder = s.ROOT / ("external_continuation_v2/qwen" if inherited else "rpeval_formal_multi_coverage_v1/generation")
        waves["inherited" if inherited else "formal"] += 1
        verified, estimates, replies = {}, {}, {}
        def replay_stage(stage, wire):
            method = "RPR_PAPER" if inherited and stage != "Actor" else RP
            unit = dict(protocol_sha256=INHERITED if inherited else FORMAL, root_id=uid, method=method, stage=stage, replicate=0)
            entry = s.read(folder / "outputs" / (s.sha(unit) + ".json"))
            assert entry["unit"] == unit and entry["status"] == "OK" and entry["request_sha256"] == s.sha(wire)
            origins[entry["origin"]] += 1
            path, status = physical(s, folder, entry, wire, roster)
            physical_counts[status] += 1
            if path is not None:
                verified[stage] = path
            replies[stage] = (wire, entry["response"]["answer"])
            return entry["response"]["answer"]

        for name, wire in estimator_requests(public, prompts).items():
            stage = "RPR_" + name.upper()
            answer = replay_stage(stage, wire)
            if not inherited:
                assert row["reader_requests"][stage] == wire and row["reader_responses"][stage] == answer
            estimates[name] = parse_object(answer)
        actor = generator_request(public, prompts, **estimates)
        assert actor["view"] == row["view"] and actor["aggregation"] == row["aggregation"]
        assert actor["request"] == row["actor_request"] and replay_stage("Actor", actor["request"]) == row["answer"]
        def from_receipt(stage, wire):
            expected, text = replies.pop(stage)
            assert expected == wire
            return text

        assert generate(task, card["sources"], uid, from_receipt) == row["answer"] and not replies
        if all(refs[t].get((uid,RP)) is not None and run["native"](card,run["run"]["rows"][uid,candidate],t) is not None
               for t in run["tracks"]):
            paired.append(uid)
            if len(verified) == 3:
                complete.append(uid)
                for stage,path in verified.items():
                    matched[RP][stage].append(path)
                for stage,path in run["run"]["executed"][uid].items():
                    matched[candidate][stage].append(path)
    assert len(paired) == json.loads(output.getvalue())["rp_cost_comparison"]["score_paired_tasks"]
    return {"development_tasks":len(roster), "terminal_answers_reproduced":sum(waves.values()),
            "waves":waves, "logical_stage_origins":origins, "physical_stage_status":physical_counts,
            "scored_pairs":len(paired), "physically_complete_scored_pairs":len(complete),
            "complete_positions":sum(roster[u]["positions"] for u in complete),
            "complete_groups":len({roster[u]["group"] for u in complete}),
            "complete_scores":{t:{RP:sum(refs[t][u,RP]["primary"] for u in complete),
                                   candidate:sum(run["native"](roster[u],run["run"]["rows"][u,candidate],t)["primary"]
                                                 for u in complete)} for t in run["tracks"]},
            "service_fingerprints":{candidate:run["service"],RP:RP_SERVICE},
            "cost_on_complete_pairs":{a:run["account"](stages, RP_SERVICE if a == RP else run["service"])["total"]
                                      for a,stages in matched.items()},
            "new_model_requests":0}


if __name__ == "__main__":
    print(json.dumps(main(), indent=2, sort_keys=True))
