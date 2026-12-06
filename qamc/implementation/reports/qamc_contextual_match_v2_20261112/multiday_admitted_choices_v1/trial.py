"""Paired writers on exact deployed admission packets from the exposed roster."""
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

from qamc.common import sha
from qamc.transport_helpers import read_reference
from wide_inventory import CORE, CROSS, RANK


HERE = Path(__file__).resolve().parent
GUIDE = """
When a constraint applies to a decision repeated across days, choose the actual
default for each affected day. Specify the value at the granularity needed to
check that constraint, including dependencies between days. If the task values
simplicity, reduce the work the family must actually do. Where availability is
unknown, give a feasible conditional choice without claiming it is confirmed.
Keep the original scope and do not turn preferences into group obligations.
"""


def read(path):
    return json.loads(path.read_bytes())


def run(repo):
    base = repo / "reports" / HERE.parent.name
    root = repo / "runs" / HERE.parent.name
    panel = read(root / "b2_direct_packet_v1/private/FROZEN.json")
    assert panel["service"] == read_reference()[1]
    roster = read(root / "multiday_task_writer_v1/private/FROZEN.json")["requests"]
    ids = sorted({uid for uid, _, _ in roster})
    assert len(ids) == 16
    capture = HERE.parent / "commissioned_soft_budget_v1/capture.py"
    writers = json.loads(subprocess.check_output([sys.executable, "-P", "-B", str(capture)], cwd=repo))
    jobs, rows = {}, {}
    for uid in ids:
        wire = writers[uid]
        prompt = wire["messages"][-1]["content"]
        if prompt.startswith("{"):
            history = json.loads(prompt)["history"]
        else:
            persona_text = prompt.split("<Personas>\n", 1)[1].split("\n<Question>", 1)[0]
            history = json.loads(persona_text)
        if not history:
            continue
        assert wire["model"] == "qwen3.8-flash"
        card = panel["cards"][uid]
        rows[uid] = dict(query=card["task"]["query"], positions=card["positions"], scores={})
        jobs[uid, "ordinary"] = wire
        system, user = wire["messages"]
        jobs[uid, "specified"] = dict(wire, messages=[dict(system, content=system["content"]+GUIDE), user])

    dest = root / HERE.name
    private = dest / "private"
    private.mkdir(mode=0o700, parents=True, exist_ok=True)
    tracks = ("DetailedJudge", "Figure14Judge")
    spec = dict(service=panel["service"], requests=sorted([u,a,sha(w)] for (u,a),w in jobs.items()),
                limits={tag:len(jobs) for tag in ("Writer", *tracks)})
    probe = RANK["PROBE"]
    with probe.runner_lock(dest/"runner.lock"):
        probe.freeze(private/"FROZEN.json", spec)
        if (private/"SETTLED.json").exists():
            return read(private/"SETTLED.json")
        cls = run_path(str(base/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=dest, PRIVATE=private)
        dispatch = cls(spec)
        answers = {}
        for cap in sorted({w["max_tokens"] for w in jobs.values()}):
            batch = {key:w for key,w in jobs.items() if w["max_tokens"] == cap}
            tag = f"Writer{cap}"
            # The shared dispatcher requires one generation configuration per stage.
            cls.__init__.__globals__["ENGINE"].CAP[tag] = len(batch)
            answers.update(dispatch.stage(tag, batch))
        for tag in tracks:
            requests = {key: dict(CORE.judge_wire_for(panel["cards"][key[0]]["score_frames"][tag], r["answer"]),
                                  model="qwen3.8-flash") for key,r in answers.items() if r["status"]=="OK"}
            grades = dispatch.stage(tag, requests, score=True)
            for uid,arm in jobs:
                cell = CROSS["score"](grades.get((uid,arm), {"status":"MISSING"}), rows[uid]["positions"], tag)
                rows[uid]["scores"].setdefault(tag,{})[arm] = cell.get("match",cell).get("matched") if cell["status"]=="OK" else None
        families = sorted({row["query"] for row in rows.values()})
        for row in rows.values():
            row["family"] = families.index(row.pop("query"))
        receipts = [read(p) for p in dest.glob("*/visible/*/record.json")]
        result = dict(rows=list(rows.values()), stats=dispatch.stats, physical=len(receipts),
                      usage_missing=sum(not r.get("usage") for r in receipts),
                      tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in receipts))
        probe.freeze(private/"SETTLED.json",result)
        return result


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve()), indent=2))
