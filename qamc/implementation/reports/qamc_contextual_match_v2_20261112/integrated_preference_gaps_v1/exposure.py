"""Trace verbatim source exposure to the final writer, offline, on development."""
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
import json
import re
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent/"source_exclusion_rescue_v1"))
with redirect_stdout(StringIO()):
    setup = run_path(str(here.parent/"source_exclusion_rescue_v1/panel.py"))
policy = setup["generate"]
p = setup["p"]
cards = setup["cards"]
adapt = run_path(str(here.parent/"empty_writer_residuals_v1/practice.py"))["adapt"]
def key(task, sources):
    return p["sha"]([task,sources])

schedule = p["read"](p["ROOT"]/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
ordered = iter(schedule.items())
assert sum(c["domain"]=="RPEval" for c in schedule.values())==151
practice = dict((u,h) for u,m,h in p["read"](p["ROOT"]/"empty_writer_residuals_v1/private/practice_jobs.json")["links"] if m=="PRACTICE")

def content_strings(text):
    yield text
    try:
        data=json.loads(text)
    except ValueError:
        return
    def walk(value):
        if isinstance(value,str):
            yield value
        elif isinstance(value,list):
            for v in value:
                yield from walk(v)
        elif isinstance(value,dict):
            for v in value.values():
                yield from walk(v)
    yield from walk(data)

writer_state = {}
writer_requests = {}
stats = Counter()
focus = {}
empty = Counter()
empty_ids = {}
def capture(task,sources,request):
    uid, scheduled = next(ordered)
    assert key(task,sources)==key(scheduled["task"],scheduled["sources"])
    def forward(stage,wire):
        if scheduled["domain"]=="RPEval" and stage in ("Actor","Writer"):
            card=cards[uid]
            assert card["partition"]=="development"
            wire=adapt(task["query"],wire)
            assert p["sha"](wire)==practice.get(uid,setup["terminal"][uid][1])
            frame=card["score_frames"]["DetailedJudge"]["messages"][1]["content"]
            gold,=re.findall(r"严格符合用户intent[:：]\s*([ABC]+)",frame)
            strings=[s for m in wire["messages"] for s in content_strings(m["content"])]
            task_only = any("<Personas>\n[]\n<Question>" in s and "<Intents>\nNone" in s for s in strings)
            if task_only:
                empty_ids[uid] = gold
                empty["tasks"] += 1
                empty.update(gold)
                empty["tasks_with_B"] += "B" in gold
                empty["tasks_with_C"] += "C" in gold
            flags=[any(source["text"] in s for s in strings) for source in sources]
            writer_state[uid] = (task_only, tuple(flags))
            writer_requests[uid] = wire
            for role, exposed in zip(gold,flags,strict=True):
                stats[role+"_total"]+=1
                stats[role+"_verbatim"]+=exposed
            if uid.endswith("170973f712068b817d5a"):
                focus.update(labels=gold, full_source_present=flags, stage=stage, explicit_empty_personas=task_only,
                             user_message_lengths=[len(m["content"]) for m in wire["messages"] if m["role"]=="user"])
        return request(stage,wire)
    return policy(task,sources,forward)

p["measure"](capture)
assert sum(stats[r+"_total"] for r in "ABC")==820 and focus
with redirect_stdout(StringIO()):
    rollup = run_path(str(here.parent/"empty_writer_residuals_v1/rollup.py"))
narrow = rollup["narrow"]
practice_scores = {u:r["PRACTICE"] for u,r in zip(rollup["prepared"]["queries"],rollup["grades"],strict=True)}
comparison = {}
for uid, gold in empty_ids.items():
    card = narrow["cards"][uid]
    family = narrow["families"][json.dumps(card["task"], sort_keys=True)]
    history = narrow["histories"][json.dumps([card["task"],card["sources"]], sort_keys=True)]
    scores = narrow["indexed"][family,history]["scores"]
    if None in scores["rp"]:
        continue
    # Both candidate versions use the empty-persona endpoint here; language practice can change its instructions.
    assert narrow["new"][uid]==narrow["old"][uid] and uid not in setup["choices"]
    pair = practice_scores.get(uid, scores["old"])
    part = "contains_C" if "C" in gold else "contains_B_no_C" if "B" in gold else "all_A"
    bucket = comparison.setdefault(part, Counter())
    bucket.update(tasks=1, positions=len(gold))
    deltas = [r-c for r,c in zip(scores["rp"],pair,strict=True)]
    if min(deltas)>0:
        bucket["rp_wins_both"] += 1
        bucket["rp_wins_both_detailed_gain"] += deltas[0]
        bucket["rp_wins_both_fig14_gain"] += deltas[1]
    for j,t in enumerate(("detailed","fig14")):
        bucket[t+"_integrated"] += pair[j]
        bucket[t+"_rp"] += scores["rp"][j]
print(json.dumps(dict(verbatim=stats, explicit_empty_personas=empty, furnishing_case=focus,
                      empty_vs_rp=comparison),indent=2))
