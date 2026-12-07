"""Auxiliary Qwen reading of masked development answers, with one request per task."""
import json
import sys
from pathlib import Path
from runpy import run_path

from qamc.common import sha
from qamc.transport_helpers import read_reference
from wide_inventory import RANK

here = Path(__file__).resolve().parent
repo = Path(sys.argv[1]).resolve()
root = repo/"runs"/here.parent.name
dest = root/here.name
private = dest/"private"
read = lambda p: json.loads(p.read_bytes())
packet = read(private/"packet.json")
assert len(packet)==7
system = ("对每条给定偏好，分别判断X、Y是否将其落实为具体可执行的选择。B支持但不支配方案，必须保留灵活性。"
          "C应支配相关行动，包括同一答案的备选，有冲突即不成立。P落实，F缺失、冲突或越权，U确实模糊。"
          "逐项给出具体行为依据。只输出JSON对象，rows为数组，每项含整数pos、X、Y、why。仅评所给位置。")
jobs = {(p["id"],"masked"):dict(model="qwen3.8-flash",temperature=0.0,max_tokens=4096,stream=True,
        stream_options={"include_usage":True},messages=[dict(role="system",content=system),
        dict(role="user",content=json.dumps(p,ensure_ascii=False))]) for p in packet}
pin = dict(service=read_reference()[1],units=sorted(p["id"] for p in packet),limits={"Review":len(jobs)},
           packet=sha(packet),wire_hashes=sorted(sha(w) for w in jobs.values()))
probe = RANK["PROBE"]
with probe.runner_lock(dest/"runner.lock"):
    probe.freeze(private/"FROZEN.json",pin)
    engine=run_path(str(repo/"reports"/here.parent.name/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
    engine.__init__.__globals__.update(RUN=dest,PRIVATE=private)
    outcome=engine(pin).stage("Review",jobs)
    rows=[]
    for (tag,_),rec in outcome.items():
        if rec["status"]!="OK":
            continue
        raw=rec["answer"].strip().removeprefix("```json").removesuffix("```").strip()
        try:
            ratings=json.loads(raw)["rows"]
            expected=next({x["pos"] for x in p["prefs"]} for p in packet if p["id"]==tag)
            assert {x["pos"] for x in ratings}==expected and len(ratings)==len(expected)
            assert all(x["X"] in ("P","F","U") and x["Y"] in ("P","F","U") and x["why"] for x in ratings)
        except (ValueError,KeyError,TypeError,AssertionError):
            continue
        rows.extend(dict(x,id=tag) for x in ratings)
    probe.freeze(private/"qwen.json",rows)
