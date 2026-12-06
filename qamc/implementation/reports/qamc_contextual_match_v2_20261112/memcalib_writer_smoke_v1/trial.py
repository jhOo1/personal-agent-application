"""Frozen three-writer comparison on the first four general-domain training tasks."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
from runpy import run_path
import argparse
import hashlib
import json

HERE = Path(__file__).resolve().parent
EXTRA = "For each fact in a memory, decide separately what it can change in the answer. Keep relevant background local to the choice it supports. Let a required condition govern the affected choice. Leave unrelated facts out. Give the final answer directly."
PREFIX = "3312bb80dc8ac12ee04b23b95749a08f2718806973b4473f6fbca79abcd90704"


def wire(messages, grading=False):
    return dict(model="qwen3.8-flash", messages=messages, temperature=0 if grading else 1,
                top_p=1, max_tokens=16384 if grading else 4096, stream=True,
                stream_options={"include_usage": True})


def main(args):
    from qamc.common import sha
    from qamc.transport_helpers import read_reference
    common = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))
    source = args.prefix.read_bytes()
    assert hashlib.sha256(source).hexdigest() == PREFIX
    rows = [r for line in source.splitlines() if (r := json.loads(line))["domain"] == "general"][:4]
    assert len(rows) == 4
    judge = run_path(str(args.author / "judge.py"))
    system = args.system.read_text()
    requests = {}
    for i, row in enumerate(rows):
        blocks = "\n".join(f"{j}. {b['memory_text'].strip()}" for j,b in enumerate(row["memory_blocks"],1))
        for arm in ("FULL", "EMPTY", "FACT"):
            user = "Potentially relevant memory:\n" + ("" if arm == "EMPTY" else blocks) + "\n\nCurrent query:\n" + row["question"].strip()
            instructions = system if arm != "FACT" else system + "\n" + EXTRA
            requests[str(i),arm] = wire([dict(role="system",content=instructions),dict(role="user",content=user)])
    dest = HERE.parents[2] / "runs" / HERE.parent.name / HERE.name
    private = dest / "private"
    private.mkdir(parents=True,exist_ok=True,mode=0o700)
    spec = dict(service=read_reference()[1], limits={"Actor":12,"Judge":12},
                requests=[sha(w) for w in requests.values()], code=sha(Path(__file__).read_bytes()),
                author_judge=sha((args.author/"judge.py").read_bytes()), data=PREFIX)
    probe = common["PROBE"]
    with probe.runner_lock(dest/"runner.lock"):
        probe.freeze(private/"FROZEN.json",spec)
        if args.freeze:
            return
        dispatch = common["Dispatch"]
        dispatch.__init__.__globals__.update(RUN=dest,PRIVATE=private)
        engine = dispatch(spec)
        answers = engine.stage("Actor",requests)
        jobs = {k:wire(judge["judge_messages"](rows[int(k[0])],v["answer"]),True)
                for k,v in answers.items() if v["status"]=="OK"}
        grades = engine.stage("Judge",jobs)
        results = []
        for key,v in answers.items():
            i,arm = key
            g = grades.get(key,{})
            cell = dict(slot=int(i),arm=arm,actor=v["status"],judge=g.get("status","unavailable"))
            if g.get("status")=="OK":
                try:
                    atoms = judge["parse_judgment"](rows[int(i)],g["answer"])["judgments"]
                    errors = ["ABC".index(a["predicted_usage_level"])-"ABC".index(a["u_star"]) for a in atoms]
                    cell.update(scs=.5**sum(map(abs,errors)),exact=int(not any(errors)),
                                transitions=Counter(a["u_star"]+a["predicted_usage_level"] for a in atoms))
                except (TypeError,ValueError,KeyError):
                    cell["judge"]="invalid"
            results.append(cell)
        out=dict(rows=results,dispatch=engine.stats,status=Counter(x["status"] for x in engine.ledger),
                 tokens=sum((x.get("usage") or {}).get("total_tokens",0) for x in engine.ledger))
        probe.freeze(private/"RESULTS.json",out)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for field in ("prefix","author","system"):
        parser.add_argument(field,type=Path)
    parser.add_argument("--freeze",action="store_true")
    main(parser.parse_args())
