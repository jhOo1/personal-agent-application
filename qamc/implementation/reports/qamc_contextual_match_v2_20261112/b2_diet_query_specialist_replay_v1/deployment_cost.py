"""Count calls made by the deployed dispatch using exact upstream response replay."""
from collections import Counter, defaultdict
import json
from runpy import run_path

from qamc.common import sha
from replay import HERE, ROOT, read
from serve_correspondence import generate
from serve_specialist import uses_specialist
from verify_rp_generation import FORMAL, INHERITED, RP

BASE = HERE.parent


def measure(generator=generate, terminal=None, upstream=None):
    pin = read(ROOT / "b2_direct_packet_v1/private/FROZEN.json")
    assert sha(pin) == read(BASE / "b2_direct_packet_v1/REGISTRATION.json")["freeze"]
    cards = pin["cards"]
    cache = read(ROOT / "b2_full_release_evaluation_v1/private/candidate_cache.json")
    assert sha(cache) == read(BASE / "b2_full_release_evaluation_v1/REGISTRATION.json")["development_cache"]
    advice_roots = {u for u,c in cards.items() if c["domain"] == "RPEval"}
    native = run_path(str(BASE / "b2_rpe_author_aggregate_v1/replay.py"))["original_rows"](advice_roots)
    gates = {r["uid"]: r for r in read(BASE / "paper_baseline_validation_156_v1/RESULT_ROWS.json")
             if r["method"] == "GEPA_SELECTED_BOUNDS" and r["uid"] in cards}
    alternative = {}
    folders = [*(ROOT / "unified_development_panel_v1").glob("development-*"),
               ROOT / "routed_expert_extension_roster_v1", ROOT / "generalist_compute_control_v1"]
    for folder in folders:
        for tag in ("ExtensionPlan", "ExtensionRoute", "ExtensionGeneral"):
            for path in (folder / tag / "visible").glob("*/record.json"):
                meta = read(path)
                uid = meta["unit"]["root_id"]
                if uid in advice_roots:
                    alternative.setdefault((uid, tag, meta["request_sha256"]), path)
    profiles, stages, sizes = defaultdict(Counter), defaultdict(Counter), defaultdict(list)
    matched_persist = Counter()
    for uid, c in cards.items():
        calls = []
        domain = c["domain"]
        def dispatch(tag, wire):
            assert not calls or calls[-1] not in ("Actor", "Writer")
            calls.append(tag)
            def observe(usage=None):
                if upstream is not None:
                    key = (uid, tag)
                    assert key not in upstream
                    upstream[key] = (domain, sha(wire), usage)
            if tag in ("Actor", "Writer"):
                # Both are final. Counting stops before generation or formatting can inspect an answer.
                if terminal is not None:
                    terminal[uid] = (tag, sha(wire))
                raise EndOfRequests
            if tag == "Selector":
                row = gates[uid]
                assert wire == row["selector_request"]
                observe()
                return {"status": "OK", "answer": row["selector_answer"]}
            if uid in native and uses_specialist(c["task"]) and tag in ("IPE", "MLE"):
                inherited = native[uid]["generation_origin"] == "EXACT_FIXED_LEGACY_TRAJECTORY"
                unit = dict(protocol_sha256=INHERITED if inherited else FORMAL, root_id=uid,
                            method="RPR_PAPER" if inherited else RP, stage="RPR_"+tag, replicate=0)
                folder = ROOT / ("external_continuation_v2/qwen" if inherited else "rpeval_formal_multi_coverage_v1/generation")
                entry = read(folder / "outputs" / (sha(unit)+".json"))
                assert entry["unit"] == unit and entry["request_sha256"] == sha(wire) and entry["status"] == "OK"
                observe(entry.get("usage"))
                return {"status": "OK", "answer": entry["response"]["answer"]}
            path = HERE.parents[2] / cache[uid]["draws"]["1"][tag]
            if uid in native and uses_specialist(c["task"]):
                path = alternative.get((uid, "ExtensionGeneral" if tag=="PacketPreparation" else tag, sha(wire)), path)
            record = read(path)
            assert record["request_sha256"] == sha(wire) and read(path.with_name("request.json")) == wire
            observe(record.get("usage"))
            return {"status":record["status"], "answer":read(path.with_name("response.json"))["answer"] if record["status"]=="OK" else None}
        try:
            result = generator(c["task"], c["sources"], dispatch)
            raise ValueError("Unexpected stop before writer: " + str(result["status"]))
        except EndOfRequests:
            pass
        profiles[domain][len(calls)] += 1
        stages[domain].update(calls)
        sizes[domain].append(len(calls))
        if domain == "PersistBench" and gates.get(uid, {}).get("score") and gates[uid]["actor_status"] == "OK":
            reference = gates[uid]
            assert reference["judge_statuses"] == {"PersistJudge": "OK"}
            matched_persist.update(tasks=1, dispatched_calls=len(calls), fixed_gate_calls=2)
    assert sum(map(len, sizes.values())) == len(cards) == 216
    return dict(persist_fixed_gate_intersection=matched_persist, tasks={k:len(v) for k,v in sizes.items()}, total_calls={k:sum(v) for k,v in sizes.items()},
                          calls_per_task=profiles, calls_by_stage=stages)


class EndOfRequests(Exception):
    pass


if __name__ == "__main__":
    print(json.dumps(measure(),indent=2,sort_keys=True))
