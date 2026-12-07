"""Run the three-expression single-call policy on the external writer's exact full-input messages."""
import json
from pathlib import Path
from runpy import run_path
import sys

from three_expression import render
from extension_trial import SHARED, score_transfer
from qamc.common import sha
from qamc.transport_helpers import read_reference
from wide_inventory import RANK

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def run(repo):
    root = repo / "runs" / HERE.parent.name
    old = root / "selectivity_withdrawal_v1/private"
    service = read_reference()[1]
    assert service == read(old/"FROZEN.json")["service"]
    cards = read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    wide = read(root/"common_writer_composition_v1/private/FROZEN.json")["cards"]
    archive = {}
    reused = {}
    for folder in ("selectivity_empty_control_v1", "selectivity_withdrawal_v1", "selectivity_name_only_control_v1", "selectivity_typography_control_v1"):
        older = root / folder / "private"
        assert read(older / "FROZEN.json")["service"] == service
        indexed = {(r["uid"],r["method"]):r for r in read(older / "SETTLED.json")["rows"]}
        for unit in read(older / "Writer_MANIFEST.json")["units"]:
            u, a = unit["unit"]["root_id"], unit["unit"]["method"]
            archive.setdefault((u, sha(unit["request"])), indexed[u,a])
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
        revised, retained = render(msg["content"], sources)
        changed = {**wire, "messages":[{**msg, "content":revised}]}
        prior = archive.get((uid,sha(changed)))
        if prior is not None:
            reused[uid] = prior
        else:
            jobs[uid,"THREE"] = changed
            evidence[uid] = retained
    assert len(jobs) + len(reused) == 31
    dest = root/HERE.name
    private = dest/"private"
    private.mkdir(exist_ok=True,parents=True,mode=0o700)
    pin = dict(service=service, limits={"Writer":len(jobs),"BenchAttrs":6*len(jobs)},
               reused={u:r["method"] for u,r in reused.items()},policy=sha((HERE/"three_expression.py").read_bytes()),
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
        rows.extend({**r,"method":"THREE"} for r in reused.values())
        probe.freeze(private/"SETTLED.json",dict(rows=rows,stats=engine.stats,ledger=engine.ledger))


if __name__=="__main__":
    run(Path(sys.argv[1]).resolve())
