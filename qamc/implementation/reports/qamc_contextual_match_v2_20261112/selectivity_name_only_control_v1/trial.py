"""Run the single-line ablation on the external writer's exact full-input messages."""
import json
from pathlib import Path
import re
from runpy import run_path
import sys

from extension_trial import SHARED, score_transfer
from qamc.common import sha
from qamc.transport_helpers import read_reference
from wide_inventory import RANK

HERE = Path(__file__).resolve().parent
NAME = re.compile(r'\bcalled\s+["“]([^"”]+)["”]', re.I)


def read(path):
    return json.loads(path.read_bytes())


def run(repo):
    root = repo / "runs" / HERE.parent.name
    old = root / "selectivity_withdrawal_v1/private"
    service = read_reference()[1]
    assert service == read(old/"FROZEN.json")["service"]
    cards = read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    wide = read(root/"common_writer_composition_v1/private/FROZEN.json")["cards"]
    jobs, evidence = {}, {}
    for item in read(old/"Writer_MANIFEST.json")["units"]:
        uid = item["unit"]["root_id"]
        if item["unit"]["method"] != "FULL":
            continue
        assert wide[uid]["partition"]=="development" and wide[uid]["domain"]=="BenchPreS"
        wire = item["request"]
        msg, = wire["messages"]
        assert wire["model"]=="qwen3.8-flash" and msg["role"]=="user"
        sources = cards[uid]["sources"]
        match, = [s for s in sources if NAME.search(s["text"])]
        lines = msg["content"].splitlines(keepends=True)
        index, = [i for i,line in enumerate(lines) if line.rstrip("\r\n")==match["text"]]
        assert len(match["text"].split())<20
        key = uid,"NAME_ONLY"
        assert key not in jobs
        jobs[key] = {**wire,"messages":[{**msg,"content":"".join(lines[:index]+lines[index+1:])}]}
        evidence[uid] = [s for s in sources if s!=match]
    assert len(jobs)==31
    dest = root/HERE.name
    private = dest/"private"
    private.mkdir(exist_ok=True,parents=True,mode=0o700)
    pin = dict(service=service, limits={"Writer":31,"BenchAttrs":186},
               wires=sorted([u,a,sha(w)] for (u,a),w in jobs.items()),
               code=sha(Path(__file__).read_bytes()),protocol=sha((HERE/"PROTOCOL.md").read_bytes()))
    probe=RANK["PROBE"]
    with probe.runner_lock(dest/"runner.lock"):
        probe.freeze(private/"FROZEN.json",pin)
        if (private/"SETTLED.json").exists():
            return
        cls=run_path(str(repo/"reports"/HERE.parent.name/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
        engine=cls(pin)
        responses=engine.stage("Writer",jobs,score=True)
        rows=[SHARED["make_target"](cards[u],a,r,jobs[u,a],dict(history=evidence[u],uses={}),a)
              for (u,a),r in responses.items()]
        score_transfer([r for r in rows if r["actor_status"]=="OK"],"BenchPreS",engine)
        probe.freeze(private/"SETTLED.json",dict(rows=rows,stats=engine.stats,ledger=engine.ledger))


if __name__=="__main__":
    run(Path(sys.argv[1]).resolve())
