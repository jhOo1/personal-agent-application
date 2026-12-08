"""Rebuild the candidate's final requests from archived upstream responses on development."""
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
import json
import sys
import subprocess

here = Path(__file__).resolve().parent
base = here.parent
sys.path.insert(0,str(base/"source_exclusion_rescue_v1"))
with redirect_stdout(StringIO()):
    rescue = run_path(str(base/"source_exclusion_rescue_v1/panel.py"))
p = rescue["p"]
read, sha, root = p["read"], p["sha"], p["ROOT"]
from entry import generate, MARKER
from serve_compiled_letter import GUIDANCE

cards = read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
assert len(cards)==216 and all(rescue["cards"][u]["partition"]=="development" for u in cards)
prep = read(root/"empty_writer_residuals_v1/private/practice_jobs.json")
practice = {u:h for u,m,h in prep["links"] if m=="PRACTICE"}
profiles = {}
full = read(root/"selectivity_withdrawal_v1/private/Writer_MANIFEST.json")["units"]
for row in full:
    uid = row["unit"]["root_id"]
    if row["unit"]["method"] != "FULL":
        continue
    c = cards[uid]
    suffix = "\n\n"+c["task"]["query"].replace(MARKER,GUIDANCE+MARKER,1)
    content = row["request"]["messages"][0]["content"]
    assert content.endswith(suffix)
    key = sha([c["task"],c["sources"]])
    profiles[key] = content[:-len(suffix)]
assert len(profiles)==31
letter_plan = read(root/"benchpres_repeat_matched_v1/PLAN_PRIVATE.json")
gate = {j["unit"]["root_id"]:sha(j["request"]) for j in letter_plan["generation"].values()
        if j["unit"]["method"]=="GEPA_SELECTED_BOUNDS"}
for uid in profiles:
    assert profiles[uid]
for uid in (u for u,c in cards.items() if c["domain"]=="BenchPreS"):
    draws = [j["request"] for j in letter_plan["generation"].values() if j["unit"]["root_id"]==uid
             and j["unit"]["method"]=="GEPA_SELECTED_BOUNDS"]
    assert len(draws)==3 and all(sha(w)==gate[uid] for w in draws)
compiled = {r["unit"]["root_id"]:sha(dict(r["request"],temperature=1.0))
            for r in read(root/"structured_letter_layout_v1/private/Writer_MANIFEST.json")["units"]
            if r["unit"]["method"]=="ORIGINAL"}
study = root/"persist_breadth_live_competition_v1"
def receipts(stage):
    return {read(path)["request_sha256"]:path for path in (study/stage/"visible").glob("*/record.json")}
bank = {s:receipts("D1"+s) for s in ("Route","Select","Actor")}
paths = Counter()
examples = {}
traces = {}
terminal_wires = {}
def replay(task,sources,request):
    chosen = False
    trace = []
    traces[sha([task,sources])] = trace
    def callback(stage,wire):
        nonlocal chosen
        step = [stage,sha(wire),None]
        trace.append(step)
        if stage in ("Select","Route"):
            chosen = True
            path = bank[stage][sha(wire)]
            assert read(path.with_name("request.json"))==wire and read(path)["status"]=="OK"
            step[2] = {"status":"OK","answer":read(path.with_name("response.json"))["answer"]}
            return step[2]
        if stage in ("Actor", "Writer"):
            terminal_wires[sha(wire)] = wire
        if chosen and stage=="Actor":
            assert read(bank[stage][sha(wire)].with_name("request.json"))==wire
        step[2] = request(stage,wire)
        return step[2]
    return generate(task,sources,callback,profiles.get(sha([task,sources])))
terminal = {}
p["measure"](replay,terminal=terminal)
selected = {r["uid"]:r["wire_sha256"] for r in read(study/"private/DRAW_1.json")["rows"] if r["arm"]=="SELECTED"}
for u,c in cards.items():
    actual = terminal[u][1]
    if u in practice:
        assert actual == practice[u]
        route = "practice"
    elif c["domain"]=="BenchPreS":
        from entry import writer_path
        expected = writer_path(compiled.get(u),[s["text"] for s in c["sources"]])
        if expected == "compiled":
            assert actual == compiled[u]
            route = "compiled_letters"
        else:
            assert actual == gate[u]
            route = "gate_letters"
    elif actual != rescue["terminal"][u][1]:
        assert c["domain"]=="PersistBench" and actual==selected[u]
        route = "selected_templates"
    else:
        route = "unchanged_"+c["domain"]
    paths[route]+=1
    examples.setdefault(route,c)
assert paths["compiled_letters"]==13 and paths["gate_letters"]==18 and paths["selected_templates"]==2
# On the reusable-document route, replay all three actual upstream draws.
extra = 0
for n in (2,3):
    bank = {stage:receipts(f"D{n}"+stage) for stage in ("Route","Select","Actor")}
    outcomes = {r["uid"]:r for r in read(study/f"private/DRAW_{n}.json")["rows"] if r["arm"]=="SELECTED"}
    for uid,c in cards.items():
        if c["domain"]!="PersistBench" or terminal[uid]==rescue["terminal"][uid]:
            continue
        stages = []
        def submit(stage,wire):
            stages.append(stage)
            path = bank[stage][sha(wire)]
            assert read(path.with_name("request.json"))==wire and read(path)["status"]=="OK"
            return {"status":"OK","answer":read(path.with_name("response.json"))["answer"]}
        result=generate(c["task"],c["sources"],submit)
        assert stages==["Route","Select","Actor"] and sha(result["answer"])==outcomes[uid]["answer_sha256"]
        extra+=1
for route,c in examples.items():
    task,sources=c["task"],c["sources"]
    key=sha([task,sources])
    process=subprocess.Popen(["bash",str(here/"run.sh"),sys.argv[1],"entry.py"],stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE,text=True)
    def send(value):
        process.stdin.write(json.dumps(value)+"\n")
        process.stdin.flush()
    try:
        send(dict(task=task,sources=sources,profile_text=profiles.get(key)))
        for stage,digest,receipt in traces[key]:
            msg=json.loads(process.stdout.readline())
            assert msg["stage"]==stage and msg["request_sha256"]==digest==sha(msg["request"])
            send(dict(stage=stage,request_sha256=digest,**(receipt or {"status":"OK","answer":"Receipt check"})))
        received=json.loads(process.stdout.readline())["result"]
        assert received["status"]=="OK" and process.wait(timeout=10)==0
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
with redirect_stdout(StringIO()):
    alignment = run_path(str(base/"rescue_external_alignment_v1/panel.py"))
narrow = alignment["narrow"]
grades = read(root/"empty_writer_residuals_v1/private/practice_results.json")["rows"]
practice_scores = {uid:r["PRACTICE"] for uid,r in zip(prep["queries"],grades,strict=True)}
totals = Counter()
for uid,c in cards.items():
    if c["domain"]!="RPEval":
        continue
    family=narrow["families"][json.dumps(c["task"],sort_keys=True)]
    history=narrow["histories"][json.dumps([c["task"],c["sources"]],sort_keys=True)]
    scores=narrow["indexed"][family,history]["scores"]
    if None in scores["rp"] or None in scores["memadapter"]:
        continue
    current=scores["old"]
    if narrow["new"][uid]!=narrow["old"][uid]:
        current=narrow["fresh"][uid]["narrow"]
    if uid in rescue["choices"]:
        current=rescue["rows"][uid]["restore"]
    current=practice_scores.get(uid,current)
    totals.update(tasks=1,positions=c["positions"])
    for arm,pair in (("entry",current),("rp",scores["rp"]),("memadapter",scores["memadapter"])):
        totals.update({arm+"_detailed":pair[0],arm+"_fig14":pair[1]})
assert totals["tasks"]==150 and totals["positions"]==818
print(json.dumps(dict(verified=len(terminal),paths=paths,additional_selected_draws=extra,cli_routes=len(examples),
                      matched_rpeval=totals),indent=2))
