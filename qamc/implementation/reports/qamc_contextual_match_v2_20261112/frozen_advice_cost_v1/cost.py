"""Measure cold logical deployment and verified upstream token usage on fixed advice inputs."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from runpy import run_path
import sys

base = Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"integrated_candidate_v1"))
with redirect_stdout(StringIO()):
    verified = run_path(str(base/"integrated_candidate_v1/verify.py"))
root, read = verified["root"], verified["read"]
cards = verified["cards"]
frames = read(root/"figure17_memgate_wide_v1/private/FROZEN.json")["cards"]
readout = defaultdict(Counter)
usage_by_stage = defaultdict(Counter)
profiles = Counter()
upstream, terminal = {}, {}
advice = {verified["sha"]([c["task"],c["sources"]]):u for u,c in cards.items() if c["domain"]=="RPEval"}
measure = verified["p"]["measure"]
incumbent = measure.__defaults__[0]
def route(task,sources,request):
    if verified["sha"]([task,sources]) in advice:
        return verified["generate"](task,sources,request)
    return incumbent(task,sources,request)
measure(route,terminal=terminal,upstream=upstream)
rank_usage = {}
needed={(u,tag,digest) for (u,tag),(domain,digest,usage) in upstream.items()
        if domain=="RPEval" and tag in ("IPE","MLE") and not usage}
for folder in ("external_continuation_v2/qwen","rpeval_formal_multi_coverage_v1/generation"):
    for path in (root/folder/"outputs").glob("*.json"):
        rec=read(path)
        unit=rec["unit"]
        key=(unit["root_id"],unit["stage"].removeprefix("RPR_"),rec["request_sha256"])
        if key in needed and rec["status"]=="OK":
            response=rec["response"]
            full_key=key+(response["answer"],)
            if response["model"]=="qwen3.8-flash" and response.get("usage"):
                assert rank_usage.setdefault(full_key,response["usage"])==response["usage"]
writer_usage={}
for path in (root/"empty_writer_residuals_v1").glob("Writer*/visible/*/record.json"):
    rec=read(path)
    if rec["unit"]["method"]=="PRACTICE" and rec["status"]=="OK":
        assert rec["request_sha256"]==verified["sha"](read(path.with_name("request.json")))
        assert rec["returned_models"]==["qwen3.8-flash"]
        writer_usage[rec["request_sha256"]]=rec["usage"]["total_tokens"]
for uid,c in cards.items():
    if c["domain"]!="RPEval":
        continue
    key=verified["sha"]([c["task"],c["sources"]])
    assert terminal[uid] == verified["terminal"][uid]
    trace = verified["traces"][key]
    assert trace[-1][1]==terminal[uid][1]
    native_open=frames[uid]["history_open"]
    assert isinstance(native_open,bool)
    group=frames[uid]["stratum"]
    profiles[len(trace)]+=1
    for cohort in ("all",group):
        counts=readout[cohort]
        counts.update(tasks=1,writer=1,frozen_calls=len(trace),lazy_ipec_calls=2+int(native_open),
                      history_open=native_open)
        if uid in verified["practice"] and trace[-1][1] in writer_usage:
            counts["matched_practice_writer_draws"]+=1
            counts["practice_writer_tokens"]+=writer_usage[trace[-1][1]]
        for tag,wire,reply in trace[:-1]:
            domain,digest,usage=upstream[uid,tag]
            assert digest==wire and domain=="RPEval"
            counts[tag]+=1
            if not usage and reply is not None:
                usage=rank_usage.get((uid,tag,digest,reply["answer"]))
            if usage and isinstance(usage.get("total_tokens"),int):
                counts["verified_preparation_calls"]+=1
                counts["verified_preparation_tokens"]+=usage["total_tokens"]
                if cohort=="all":
                    usage_by_stage[tag].update(calls=1,tokens=usage["total_tokens"])
assert sum(profiles.values())==151
print(json.dumps(dict(cohorts=readout,preparation_receipts=usage_by_stage,cold_call_histogram=profiles),indent=2))
