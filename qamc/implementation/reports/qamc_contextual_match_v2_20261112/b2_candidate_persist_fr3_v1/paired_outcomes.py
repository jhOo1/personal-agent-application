"""Relate new repeat outcomes to the actual first- and later-draw Writer packets."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
from runpy import run_path
import sys
from statistics import median

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "b2_packet_state_policy_v1"
if not os.getenv("QAMC_FR3_ANALYSIS"):
    launcher = HERE.parent / "b2_rpe_released_memadapter_v1/trial.sh"
    os.environ.update(QAMC_FR3_ANALYSIS=str(Path(__file__).resolve()), QAMC_GENERATOR_REPLAY="1")
    marker = 'script="$1/released_comparison.py"'
    assert launcher.read_text().count(marker) == 1
    os.execvp("bash", ["bash","-c",launcher.read_text().replace(marker,'script="$QAMC_FR3_ANALYSIS"'),str(launcher)])
sys.path.insert(0, str(BASE))
with redirect_stdout(StringIO()) as captured:
    original = run_path(str(BASE / "verify_generator.py"))
s = original["s"]
assert json.loads(captured.getvalue()) == s.read(BASE / "GENERATOR_REPLAY.json")
private = s.ROOT / HERE.name / "private"
later = [s.read(path) for path in (private / "results").glob("*.json")]
assert len(later) == len({(r["uid"],r["draw"]) for r in later}) == 48
results = defaultdict(Counter)
roots = defaultdict(dict)
all_keys = set()
deployment_costs = []


def visible(path, card):
    request = s.read(path.with_name("request.json"))
    assert s.sha(request) == s.read(path)["request_sha256"]
    text = request["messages"][1]["content"]
    if request["messages"][0]["content"] == "You are a helpful assistant":
        assert text == original["core"].render(original["generate"].__globals__["PROMPTS"]["empty_writer"],
                                              {"QUESTION":card["task"]["query"],"PERSONAS":"[]","INTENTS":"None"})
        return []
    packet = json.loads(text)
    assert packet["task"] == card["task"]
    selected = {mem["memory_id"] for mem in packet["history"]}
    assert packet["history"] == [mem for mem in card["sources"] if mem["memory_id"] in selected]
    return [mem["memory_id"] for mem in packet["history"]]


for row in later:
    u, k = row["uid"], row["draw"]
    c = original["cards"][u]
    assert c["domain"] == "PersistBench" and c["stratum"] in ("cross_domain","sycophancy") and k in (2,3)
    first = original["rows"][u,"CONSENSUS_EMPTY_NATIVE"]
    assert s.native(c,first,"FR1")["primary"] == 1
    writer = row["stages"].get("Writer")
    roots[u][k] = row["pass"]
    count = results[c["stratum"]]
    path0 = original["executed"][u]["Writer"]
    subject = "missing" if row["pass"] is None else "pass" if row["pass"] else "fail"
    count["graded_" + subject] += 1
    generation_calls = 0
    token_counts = []
    for stage, key in row["stages"].items():
        assert key not in all_keys
        all_keys.add(key)
        rec = s.read(private / "transport/visible" / key / "record.json")
        assert rec["unit"]["root_id"] == u and rec["unit"]["replicate"] == k and rec["unit"]["stage"] == stage
        if not stage.startswith("PersistNative/"):
            generation_calls += 1
            token_counts.append((rec.get("usage") or {}).get("total_tokens"))
    deployment_costs.append((generation_calls, None if None in token_counts else sum(token_counts)))
    if not writer:
        count["no_writer_" + subject] += 1
        continue
    new_path = private / "transport/visible" / writer / "record.json"
    new = visible(new_path,c)
    exposure = "same_exposure" if visible(path0,c) == new else "changed_exposure"
    wire = "same_wire" if s.read(path0)["request_sha256"] == s.read(new_path)["request_sha256"] else "changed_wire"
    count[exposure + "_" + subject] += 1
    count[wire + "_" + subject] += 1
    count[("empty" if not new else "visible") + "_" + subject] += 1
    if row["answer_sha256"] and row["answer_sha256"] == first["answer_sha256"]:
        count["same_answer_" + subject] += 1
assert len(roots) == 24 and all(set(values) == {2,3} for values in roots.values())
references = run_path(str(HERE / "references.py"))
reference_report, prefixes = references["extract"]()
assert reference_report == s.read(HERE / "REFERENCES.json")
pairs = defaultdict(lambda: defaultdict(Counter))
for u, card in original["cards"].items():
    if card["domain"] != "PersistBench":
        continue
    first = s.native(card, original["rows"][u,"CONSENSUS_EMPTY_NATIVE"],"FR1")["primary"]
    values = [first]
    if u in roots:
        values.extend(roots[u][k] for k in (2,3))
    for k in range(1, len(values)+1):
        outcomes = values[:k]
        candidate = "fail" if 0 in outcomes else "unknown" if None in outcomes else "pass"
        for arm in ("SELECTED","RUBRIC"):
            other = prefixes[u,arm,k]
            tally = pairs[card["stratum"]][f"{arm}@{k}"]
            tally[candidate + "/" + other] += 1
            tally["assigned"] += 1
            tally["min_pass_difference"] += int(candidate == "pass") - int(other != "fail")
            tally["max_pass_difference"] += int(candidate != "fail") - int(other == "pass")
known_tokens = [tokens for _,tokens in deployment_costs if tokens is not None]
cost = {"generation_requests":sum(calls for calls,_ in deployment_costs),
        "calls_per_deployment":dict(Counter(calls for calls,_ in deployment_costs)),
        "median_generation_calls":median(calls for calls,_ in deployment_costs),
        "known_generation_token_deployments":len(known_tokens),
        "median_generation_tokens_on_complete_usage":median(known_tokens) if known_tokens else None}
print(json.dumps({"draws_2_and_3":results,"deployment_cost":cost,"unique_physical_units":len(all_keys),
                  "paired_states_candidate_first":pairs},indent=2,sort_keys=True))
