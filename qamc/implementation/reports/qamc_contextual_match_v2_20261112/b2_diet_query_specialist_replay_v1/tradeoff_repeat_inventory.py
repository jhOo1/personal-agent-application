"""Look for distinct successful KEEP draws in named exposed development studies."""
import json
import sys
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

def read(path):
    return json.loads(path.read_bytes())

def digest(wire):
    return sha256(json.dumps(wire, ensure_ascii=False, sort_keys=True,
                             separators=(",", ":")).encode()).hexdigest()

root = Path(sys.argv[1])
parents = ("qamc_p_fixed_writer_history_v1", "qamc_p_fixed_writer_history_v1_independent")
grades = [read(root / f / "private/SETTLED.json")["grades"]["DetailedJudge"]
          for f in ("qamc_p_fixed_writer_qwen_grading_v1", parents[1])]
cards = read(root / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
baseline = {}
for study in parents:
    for path in (root / study).glob("Writer*/visible/*/record.json"):
        rec = read(path)
        u = rec["unit"]["root_id"]
        if rec["unit"]["method"] != "KEEP" or cards[u]["stratum"] != "contains_C":
            continue
        arms = [(g.get(u, {}).get("KEEP", {}), g.get(u, {}).get("EMPTY", {})) for g in grades]
        if not all(k.get("status") == e.get("status") == "OK" and
                   all(type(a.get(f)) is int for a in (k,e) for f in ("FM","OPB")) and
                   k["FM"] < e["FM"] and k["OPB"] > e["OPB"] for k,e in arms):
            continue
        assert digest(read(path.with_name("request.json"))) == rec["request_sha256"]
        baseline[u] = (rec["reference_config_sha256"], rec["request_sha256"],
                       rec["started_unix"], read(path.with_name("response.json"))["answer"])
assert len(baseline) == 10

studies = ("b2_direct_packet_v1", "b2_open_writer_contract_v1", "b2_packet_writer_cross_v1",
           "b2_packet_writer_cross_v1_deployment", "b2_static_capability_trial_v1",
           "b2_independent_admission_v1", "b2_internal_diet_influence_v1",
           "b2_static_consensus_cross_v1", "qamc_p_gain_repeat_v1", "qamc_p_raw_history_v1",
           "qamc_p_source_only_58_v1")
draws = defaultdict(dict)
coverage = {}
for study in studies:
    counts = Counter()
    assert (root / study).is_dir()
    for path in (root / study).glob("*/visible/*/record.json"):
        rec = read(path)
        u = rec["unit"]["root_id"]
        if u not in baseline:
            continue
        service, request, started, answer = baseline[u]
        if (rec["reference_config_sha256"],rec["request_sha256"]) != (service, request):
            continue
        counts["matching_record"] += 1
        assert digest(read(path.with_name("request.json"))) == request
        if rec["status"] != "OK" or rec["started_unix"] == started:
            continue
        text = read(path.with_name("response.json"))["answer"]
        draws[u][rec["started_unix"]] = text != answer
        counts["distinct_start_ok"] += 1
    coverage[study] = dict(counts)
print(json.dumps(dict(studies=coverage, enrolled=len(baseline), tasks_with_repeat=len(draws),
                      distinct_start_draws=sum(map(len,draws.values())),
                      tasks_with_different_answer=sum(any(d.values()) for d in draws.values())),
                 indent=2))
