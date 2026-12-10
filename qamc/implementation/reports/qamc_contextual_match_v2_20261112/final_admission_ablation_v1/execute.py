from collections import Counter
from pathlib import Path
from runpy import run_path
import json
import sys

from trial import HERE, BASE, RESEARCH, bypass
from matched import Matched, read, pin, sha

root = RESEARCH/"runs"/BASE.name
private = root/HERE.name/"private"
trace = read(private/"TRACE.json")
cards = read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
cards = {u:cards[u] for u in trace}
assert len(cards) == 151 and len({c["group"] for c in cards.values()}) == 35

sys.path[:0] = [str(BASE / n) for n in ("integrated_candidate_v1","source_exclusion_rescue_v1","dominant_packet_contrast_v1","b2_diet_query_specialist_replay_v1")]
from entry_render import generate

cohorts = """integrated_fresh_rpeval_v1 integrated_rpeval_complement_v1 integrated_rpeval_complement_v2
qwen_fixed_judge_wide_v1 qamc_p_fixed_writer_history_v1 qamc_p_fixed_writer_history_v1_independent
unified_development_panel_v1 routed_expert_extension_roster_v1 generalist_compute_control_v1 b2_direct_packet_v1
adaptive_capability_composition_v1 empty_writer_residuals_v1 dominant_packet_contrast_v1 dominant_packet_remainder_v1 dominant_source_rescue_v1
qamc_p_fixed_writer_qwen_grading_v1 source_balanced_release_crossover_v1 b2_rpe_diet_query_specialist_v1
b2_closed_writer_regression_v1 rpe_ipe_fresh_repeat_v1 rpe_generation_contract_crossover_v1 rpe_memgate_language_wide_v1
rpeval_generative_quality_regrade_v1 b2_open_history_narrowing_v1 b2_packet_state_policy_v1""".split()
engine = Matched(root,HERE.name, cards,cohorts,dict(trace=sha(trace),contrast="valid reader admission only",
                                                    primary="Qwen Figure14",resample="changed terminal requests"))
history = {u:dict(r["trace"]) for u,r in trace.items()}
class Need(Exception):
    def __init__(self,stage,wire):
        self.stage,self.wire=stage,wire

def advance(uid, replies, writer=None):
    def request(stage,wire):
        digest = sha(wire)
        if stage in ("Actor","Writer"):
            if writer is not None:
                assert digest==writer[0]
                return writer[1]
            raise Need(stage,wire)
        if digest in replies:
            return replies[digest]
        raise Need(stage,wire)
    c=cards[uid]
    return generate(c["task"],c["sources"],request)

wires, failed = {}, {}
with bypass():
    for step in range(10):
        pending={}
        for u in cards.keys()-wires.keys()-failed.keys():
            try:
                delivery=advance(u,history[u])
                assert delivery["status"]!="OK"
                failed[u]=delivery
            except Need as req:
                if req.stage in ("Actor","Writer"):
                    wires[u]=req.wire
                else:
                    pending[u,req.stage]=req.wire
        if not pending:
            break
        for k,reply in engine.stage(f"Preparation{step}",pending).items():
            history[k[0]][sha(pending[k])]=reply
assert len(wires)+len(failed)==151
changed={u for u in wires if wires[u]!=trace[u]["production"]}
jobs={(u,"production"):r["production"] for u,r in trace.items()}
jobs.update({(u,"bypass"):wires[u] for u in changed})
answers=engine.stage("Writer",jobs)
repeat=engine.stage("FreshProduction",{(u,"repeat"):jobs[u,"production"] for u in changed},fresh=True)
answers.update(repeat)
for u in wires.keys()-changed:
    answers[u,"bypass"]=answers[u,"production"]
for u in failed:
    answers[u,"bypass"]=failed[u]
# Apply the deployed post-writer return logic to each valid raw actor delivery.
for (u,arm),reply in list(answers.items()):
    if reply["status"] != "OK":
        continue
    if arm=="bypass":
        with bypass():
            result=advance(u,history[u],(sha(wires[u]),reply))
    else:
        result=advance(u,trace[u]["trace"],(sha(trace[u]["production"]),reply))
    answers[u,arm]=dict(status=result["status"],answer=result["answer"])
audit=run_path(str(BASE/"rpeval_generative_quality_regrade_v1/trial.py"))
track=audit["FIGURE"]
valid={k:audit["wire_for"](cards[k[0]],track,r["answer"],audit["QWEN"]) for k,r in answers.items() if r["status"]=="OK"}
receipts=engine.stage("Figure14", valid)
scores={k:audit["validated"](receipts.get(k,{}).get("answer"),track,cards[k[0]]["positions"]) for k in answers}
pin(private/"SCORES.json",[[u,a,s] for (u,a),s in sorted(scores.items())])
pin(private/"CHANGED.json",sorted(changed))
print(json.dumps(dict(changed=len(changed),upstream_failures=len(failed),cost=engine.stats), indent=2))
pin(private/"COST.json",engine.stats)
