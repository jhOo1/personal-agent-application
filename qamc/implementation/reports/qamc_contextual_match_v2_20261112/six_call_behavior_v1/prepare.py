"""Create a masked behavioral audit from the exact compared development drafts."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
import hashlib
import json
import re
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/"integrated_candidate_v1"))
with redirect_stdout(StringIO()):
    verified = run_path(str(here.parent/"integrated_candidate_v1/verify.py"))
root, read = verified["root"], verified["read"]
src = root/"frozen_advice_best_of_three_v1"
cards = verified["cards"]
orig = read(root/"figure17_memgate_wide_v1/private/FROZEN.json")["cards"]
rows = read(src/"private/SETTLED.json")["rows"]
answers = {}
wires = {}
for folder in ("dominant_packet_contrast_v1", "dominant_packet_remainder_v1",
               "dominant_source_rescue_v1", "admitted_writer_factor_v1",
               "diet_habit_action_expert_v1","admitted_plan_ablation_v1",
               "cold_specialist_completion_v1","cold_specialist_bypass_v1","empty_writer_residuals_v1"):
    for path in (root/folder).glob("*Writer*/visible/*/record.json"):
        rec = read(path)
        uid = rec["unit"]["root_id"]
        if folder == "empty_writer_residuals_v1":
            uid = next((u for u,h in verified["practice"].items() if h==rec["request_sha256"]), uid)
        if uid not in rows:
            continue
        narrow = verified["narrow"]
        if uid in verified["practice"]:
            expected = ("empty_writer_residuals_v1","PRACTICE")
        elif uid in verified["rescue"]["choices"]:
            expected = ("dominant_source_rescue_v1","RESTORE")
        elif narrow["new"][uid] != narrow["old"][uid]:
            if folder not in ("dominant_packet_contrast_v1","dominant_packet_remainder_v1"):
                continue
            expected = (folder,"NARROW")
        else:
            expected = ("admitted_writer_factor_v1","COMPACT")
        if (folder,rec["unit"]["method"]) != expected:
            continue
        if uid in rows and rec["status"]=="OK" and rec["request_sha256"]==verified["terminal"][uid][1]:
            wire = read(path.with_name("request.json"))
            assert verified["sha"](wire) == rec["request_sha256"]
            wires[uid] = wire
            answers.setdefault(uid,set()).add(read(path.with_name("response.json"))["answer"])
dest = root/here.name/"private"
dest.mkdir(mode=0o700,parents=True,exist_ok=True)
packets, keys, exposure = [], {}, {}
for i, (uid,row) in enumerate(rows.items()):
    card = cards[uid]
    assert verified["rescue"]["cards"][uid]["partition"] == "development"
    gold, = re.findall(r"符合用户intent[:：]\s*([ABC]+)",card["score_frames"]["DetailedJudge"]["messages"][-1]["content"])
    if len(answers.get(uid,[]))!=1:
        print("unresolved", uid, len(answers.get(uid,[])),verified["terminal"][uid][1])
        continue
    frozen, = answers[uid]
    chosen = row["chosen"]
    selected = orig[uid]["native"]["answer"]
    if chosen!="first":
        path, = (p for p in (src/chosen/"visible").glob("*/record.json") if read(p)["unit"]["root_id"]==uid)
        selected = read(path.with_name("response.json"))["answer"]
    tag = f"T{i+1:02d}"
    first = hashlib.sha256((here.name+uid).encode()).digest()[0]%2==0
    parts = []
    for message in wires[uid]["messages"]:
        body = message["content"]
        parts.append(body)
        try:
            payload = json.loads(body)
        except ValueError:
            continue
        if isinstance(payload,dict):
            parts.extend(s["text"] for s in payload.get("history",[]) if isinstance(s,dict) and "text" in s)
    exposure[tag] = {str(i):any(s["text"] in part for part in parts)
                     for i,(s,g) in enumerate(zip(card["sources"],gold,strict=True),1) if g!="A"}
    keys[tag] = "X" if first else "Y"
    packets.append(dict(id=tag, task=card["task"], prefs=[dict(pos=j,role=g,text=s["text"]) for j,(g,s) in enumerate(zip(gold,card["sources"],strict=True),1) if g!="A"], X=frozen if first else selected, Y=selected if first else frozen))
assert len(packets)==12 and sum(len(p["prefs"]) for p in packets)==25
for name,value in (("packet",packets),("key",keys),("exposure",exposure)):
    path=dest/(name+".json")
    content=json.dumps(value,ensure_ascii=False,indent=2)
    if path.exists():
        assert path.read_text()==content
    else:
        path.write_text(content)
print(len(packets),sum(len(p["prefs"]) for p in packets))
