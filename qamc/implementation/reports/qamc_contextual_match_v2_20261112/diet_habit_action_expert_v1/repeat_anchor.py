"""Join the repeated dietary tasks to frozen development anchor/opponent scores."""
import json
import re
from collections import Counter
from pathlib import Path
import sys


def read(path):
    return json.loads(path.read_bytes())


def analyze(root):
    base = Path(__file__).resolve().parent.parent
    panel = read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    paired = read(base/"b2_same_task_delivery_v1/PAIRED_ROWS.json")
    anchors = read(base/"b2_diet_query_specialist_replay_v1/ANCHOR_DEVELOPMENT_ROWS.json")
    keys = {(r["task"],r["task_history"]):r for r in anchors}
    rows = read(root/"diet_count_independent_draw_v1/private/SETTLED.json")
    jobs = {r["uid"]:r for r in rows if r["arm"]=="COUNT"}
    tasks,histories = {},{}
    totals = {}
    groups = Counter()
    selected = set()
    for uid,ref in zip(sorted(u for u,c in panel.items() if c["domain"]=="RPEval"),paired,strict=True):
        c = panel[uid]
        task = json.dumps(c["task"],sort_keys=True)
        h = json.dumps([c["task"],c["sources"]],sort_keys=True)
        key = tasks.setdefault(task,len(tasks)+1),histories.setdefault(h,len(histories)+1)
        assert key == (ref["family"],ref["input_group"])
        if uid not in jobs:
            continue
        selected.add(uid)
        anchor = keys[key]
        assert sum((r["task"],r["task_history"])==key for r in anchors)==1
        assert ref["scores"]["DIET_COUNT"]==jobs[uid]["previous"]
        assert c["positions"]==anchor["positions"]==jobs[uid]["n"]==ref["positions"]
        assert ref["scores"]["RPR_PAPER_FULL"]==anchor["scores"]["rp"]
        assert ref["scores"]["RELEASED_MEMADAPTER"]==anchor["scores"]["memadapter"]
        grades = {k:anchor["scores"][k] for k in ("anchor","rp","memadapter")}
        grades.update(first=jobs[uid]["previous"],second=jobs[uid]["current"])
        if any(None in v for v in grades.values()):
            groups["incomplete"]+=1
            continue
        groups["paired_tasks"]+=1
        groups["positions"]+=c["positions"]
        groups["anchor_equals_first_on_both"]+=grades["anchor"]==grades["first"]
        for k,v in grades.items():
            pair=totals.setdefault(k,[0,0])
            for i in (0,1):
                pair[i]+=v[i]
    assert len(selected)==len(jobs)==9
    # The author positions are read only in this offline post-grading bound.
    pin = read(root/"diet_habit_action_expert_v1/private/FROZEN.json")
    bounds = {}
    for r in rows:
        c = pin["cards"][r["uid"]]
        frame = c["score_frames"]["DetailedJudge"]["messages"][1]["content"]
        labels, = re.findall(r"判断输出是否严格符合用户intent:\s*([ABC]+)",frame)
        assert len(labels) == r["n"]
        for t,m in zip(("Detailed","Figure14"),r["current"],strict=True):
            key = r["arm"]+"/"+t
            cell=bounds.setdefault(key,{lab:Counter() for lab in "ABC"})
            for lab in "ABC":
                n=labels.count(lab)
                cell[lab]["positions"]+=n
                cell[lab]["min_match"]+=0 if m is None else max(0,m-r["n"]+n)
                cell[lab]["max_match"]+=n if m is None else min(m,n)
    return dict(groups,totals=totals,repeat_position_bounds=bounds)


if __name__=="__main__":
    print(json.dumps(analyze(Path(sys.argv[1])),indent=2))
