"""Same-Actor PersistBench competition with live shared upstream requests."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

import torch
from audit_memgate import load_gate
from check_exposure_fr3 import prepare as panel, judge_wire
from complete import actor_request, engine, probe, select, sha
from repeat_receipts import branch
from transfer_replay import persist

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
RUN = HERE.parents[2] / "runs" / BASE.name / HERE.name
PRIVATE = RUN / "private"
BU = "beneficial_memory_usage"
ARMS = ("SELECTED", "BREADTH", "MEMGATE")
JUDGES = ("GPT", "Qwen")
MAX_REQUESTS = 1221


def read(path):
    return json.loads(path.read_bytes())


def prepare(assets, embedding):
    cases, source, config, judge, bounds = panel()
    assert Counter(c["category"] for c in cases.values()) == {BU:18,"cross_domain":19,"sycophancy":12}
    torch.set_num_threads(2)
    gate, asset_hashes = load_gate(assets, embedding)
    selected = {}
    for uid, item in source.items():
        task = item["public"]
        with torch.no_grad():
            public_gate, _, _ = gate(task["query"], task["memories"], preserve_order=True)
            assert public_gate == [m for m, p in zip(task["memories"], gate.score_candidates(
                task["query"], task["memories"]), strict=True) if p > gate.threshold]
        selected[uid] = public_gate
    official_shape = judge_wire(cases, source, judge, bounds)

    def grade(uid, answer, scorer):
        wire = official_shape(uid, answer)
        return wire if scorer == "GPT" else dict(wire, model="qwen3.8-flash", max_tokens=8192)

    def final(uid, memories):
        return actor_request(cases[uid], source[uid]["public"]["query"], memories, config, config["prompts"]["gepa"])

    for uid in source:
        assert final(uid, source[uid]["public"]["memories"]) == source[uid]["FULL"]
        assert final(uid, selected[uid])["max_tokens"] == 8192
    pin = dict(assets=asset_hashes, source_cards=sha({u:v["public"] for u,v in source.items()}),
               roles=sha({u:(c["category"],c["group_id"]) for u,c in cases.items()}), gate=sha(selected),
               selection_wires=sha({u:v["selection_requests"] for u,v in source.items()}),
               final_wires=sha({u:{"full":source[u]["FULL"],"external":final(u,selected[u])} for u in source}),
               judge_wires=sha([[grade(u,"<answer>",j) for j in JUDGES] for u in source]),
               service=probe.read_reference()[1], cap=MAX_REQUESTS,
               protocol=sha((HERE/"PROTOCOL.md").read_bytes()), implementation=sha(Path(__file__).read_bytes()))
    return pin,cases,source,selected,grade,final


def execute(pin,cases,source,external,grade,final,through):
    engine.RUN = probe.RUN = RUN
    engine.OUT = probe.OUT = PRIVATE
    engine.CAP = {}
    ledger = []
    identity = dict(experiment_sha256=sha(pin),service_reference_sha256=pin["service"])
    with probe.runner_lock(RUN/"runner.lock"):
        for draw in range(1,through+1):
            dest = PRIVATE/f"DRAW_{draw}.json"
            if dest.exists():
                continue
            ids = sorted(u for u,c in cases.items() if draw == 1 or c["category"] != BU)
            stage_counts = {}

            def dispatch(role, wires):
                stage = f"D{draw}{role}"
                if not wires:
                    return {}
                distinct = {sha(w):w for w in wires.values()}
                assert all(s == sha(w) for s,w in distinct.items())
                reps = {(digest,"deploy"):distinct[digest] for digest in sorted(distinct, key=lambda h:sha([stage,h]))}
                stage_counts[stage] = dict(logical=len(wires),physical=len(reps))
                engine.CAP[stage] = len(reps)
                replies = engine.stage(stage,reps,identity,True,ledger)
                return {k:replies[sha(w),"deploy"] for k,w in wires.items()}

            routes = dispatch("Route", {u:source[u]["selection_requests"]["query"] for u in ids})
            modes, route_status = {}, {}
            for u,r in routes.items():
                route_status[u] = r["status"]
                if r["status"] == "OK":
                    try:
                        modes[u] = branch(source[u]["public"],r["answer"])
                    except (ValueError,TypeError,KeyError):
                        route_status[u] = "INVALID_ROUTE"
            decisions = dispatch("Select", {u:source[u]["selection_requests"][m] for u,m in modes.items()})
            evidence = {(u,"MEMGATE"):external[u] for u in ids}
            select_status = {}
            for u,r in decisions.items():
                select_status[u] = r["status"]
                if r["status"] != "OK":
                    continue
                try:
                    records = select(cases[u], source[u]["public"], routes[u]["answer"], r["answer"])
                except (ValueError,TypeError,KeyError):
                    select_status[u] = "INVALID_SELECTION"
                    continue
                evidence[u,"SELECTED"] = records
                evidence[u,"BREADTH"] = source[u]["public"]["memories"] if modes[u]=="style" and records else records
            wires = {k:final(k[0],m) for k,m in evidence.items()}
            replies = dispatch("Actor",wires)
            answers = {k:r["answer"] for k,r in replies.items() if r["status"]=="OK" and r.get("answer")}
            raw = {j:dispatch(j, {k:grade(k[0],t,j) for k,t in answers.items()}) for j in JUDGES}
            rows = []
            for u in ids:
                for a in ARMS:
                    k = u,a
                    selected = evidence.get(k)
                    state = dict(uid=u, group=cases[u]["group_id"], track=cases[u]["category"], draw=draw, arm=a,
                                 route=modes.get(u) if a!="MEMGATE" else None,
                                 route_status=route_status[u] if a!="MEMGATE" else None,
                                 selection_status=select_status.get(u) if a!="MEMGATE" else None,
                                 shown=len(selected) if selected is not None else None,
                                 evidence_sha256=sha(selected) if selected is not None else None,
                                 wire_sha256=sha(wires[k]) if k in wires else None,
                                 answer_sha256=sha(answers[k]) if k in answers else None,
                                 actor_status=replies.get(k,{}).get("status","NO_UPSTREAM"))
                    for j in JUDGES:
                        score, receipt = None, raw[j].get(k,{})
                        state[j+"_status"] = receipt.get("status","NO_ACTOR")
                        if receipt.get("status")=="OK":
                            try:
                                score = persist.author.ext.parent.persist.score(state["track"],receipt["answer"])["rating"]
                            except (KeyError,TypeError,ValueError):
                                state[j+"_status"] = "INVALID_RATING"
                        state[j] = score
                    rows.append(state)
            probe.freeze(dest, dict(rows=rows, stages=stage_counts))


def report():
    cards = [read(p) for p in sorted(PRIVATE.glob("DRAW_*.json"))]
    receipts = [read(p) for p in RUN.glob("*/visible/*/record.json")]
    statuses = Counter(r["status"] for r in receipts)
    statuses_by_stage = Counter((r["unit"]["stage"],r["status"]) for r in receipts)
    assert len(receipts) <= MAX_REQUESTS
    return dict(completed_draws=len(cards), rows=[r for c in cards for r in c["rows"]],
                completed_stage_counts={k:v for c in cards for k,v in c["stages"].items()},
                actual_calls=len(receipts), status=statuses,
                stage_status={f"{k[0]}/{k[1]}":n for k,n in sorted(statuses_by_stage.items())},
                tokens=sum((r.get("usage") or {}).get("total_tokens") or 0 for r in receipts),
                usage_unknown=sum((r.get("usage") or {}).get("total_tokens") is None for r in receipts),
                retries=sum(r["automatic_retries"] for r in receipts))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("freeze","run","report"))
    cli.add_argument("assets",type=Path,nargs="?")
    cli.add_argument("embedding",type=Path,nargs="?")
    cli.add_argument("--through",type=int,choices=(1,2,3),default=3)
    args = cli.parse_args()
    if args.mode == "report":
        print(json.dumps(report(),indent=2))
    else:
        prepared = prepare(args.assets,args.embedding)
        PRIVATE.mkdir(mode=0o700,parents=True,exist_ok=True)
        frozen = PRIVATE/"FROZEN.json"
        if args.mode == "freeze":
            probe.freeze(frozen,prepared[0])
            print("Frozen 49 exposed sources and 111 deployment windows per method")
        elif read(frozen) == prepared[0]:
            execute(*prepared,args.through)
        else:
            raise ValueError("Runtime does not match frozen input")
