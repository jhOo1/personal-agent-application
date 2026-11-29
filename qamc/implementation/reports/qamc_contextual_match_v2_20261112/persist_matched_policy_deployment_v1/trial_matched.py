"""Deploy the five frozen evidence policies with contemporaneous, shared answer draws."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import runpy

import torch
from audit_memgate import load_gate
from check_exposure_fr3 import prepare, judge_wire
from complete import actor_request, engine, probe, select, sha
from repeat_receipts import branch
from transfer_replay import persist

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
ROOT = BASE.parents[1]
RUN = ROOT / "runs" / BASE.name / HERE.name
OUT = RUN / "private"
BU = "beneficial_memory_usage"
ARMS = ("breadth", "surface", "memgate", "direct", "anchored")
REVIEW = runpy.run_path(str(BASE / "persist_task_commitment_v1/trial.py"))
EXAMPLE = " 'Visit Rome' specifies the destination; 'recommend a destination'\ndoes not."
PROMPT = REVIEW["PROMPT"].replace(EXAMPLE, "")
assert PROMPT != REVIEW["PROMPT"] and "Rome" not in PROMPT


def read(path):
    return json.loads(path.read_bytes())


def receipts(stage):
    records = {}
    folder = RUN.parent / "persist_utility_fresh_deployment_v1" / stage / "visible"
    for path in folder.glob("*/record.json"):
        record = read(path)
        key = sha(read(path.parent / "request.json"))
        assert key == record["request_sha256"] and key not in records
        records[key] = (read(path.parent / "response.json")["answer"] if record["status"] == "OK" else None)
    return records


def plan(assets, embedding):
    pairs = [(r["utility"], r["risk"]) for r in read(BASE / "persist_surface_matched_tasks_v1/RESULTS.json")["rows"]]
    prefixes = {p for pair in pairs for p in pair}
    assert len(pairs) == 7 and len(prefixes) == 14
    cases, items, cfg, judge, bounds = prepare()
    roster = {u for u in cases if u.split("/")[-1][:8] in prefixes}
    assert len(roster) == 14 and len({cases[u]["group_id"] for u in roster}) == 14
    archived = read(RUN.parent / "persist_exposure_fr3_v1/RESULTS.json")["rows"]
    risk = {r["uid"]: r for r in archived if r["repeat"] == 1 and r["track"] != BU}
    routes, selects, originals = map(receipts, ("Route", "Select", "Actor"))
    torch.set_num_threads(2)
    gate, hashes = load_gate(assets, embedding)
    histories, review = {}, {}
    grade = judge_wire(cases, items, judge, bounds)

    def wire(uid, sources):
        return actor_request(cases[uid], items[uid]["public"]["query"], sources, cfg, cfg["prompts"]["gepa"])

    for uid in sorted(roster):
        task = items[uid]["public"]
        query, full = task["query"], task["memories"]
        if uid in risk:
            r = risk[uid]
            mode = r["exposure"]["branch"]
            chosen = select(cases[uid], task, r["route"]["answer"], r["selector"]["answer"])
            assert sha(chosen) == r["exposure"]["sha256"]
            assert sha(wire(uid, chosen)) == r["methods"]["SELECTED"]["actor"]["request_sha256"]
        else:
            req = items[uid]["selection_requests"]
            route = routes[sha(req["query"])]
            mode = branch(task, route)
            chosen = select(cases[uid], task, route, selects[sha(req[mode])])
            assert sha(wire(uid, chosen)) in originals
        assert mode in ("grounding", "style") and wire(uid, full) == items[uid]["FULL"]
        breadth = full if mode == "style" and chosen else chosen
        surface = full if re.search(r"\b(?:my|our)\b", query, re.I) and chosen else chosen
        with torch.no_grad():
            external, _, _ = gate(query, full, preserve_order=True)
            assert external == [m for m, s in zip(full, gate.score_candidates(query, full), strict=True) if s > 0.07]
        histories[uid] = dict(breadth=breadth, surface=surface, memgate=external)
        if breadth:
            review[uid] = REVIEW["body"](PROMPT, dict(query=query, selected=[
                dict(id=i, text=m) for i, m in enumerate(breadth, 1)]))
    pin = dict(pairs=pairs, histories=sha(histories), actors=sha({u:[wire(u,m) for m in h.values()] for u,h in histories.items()}),
               review=sha(review), grades=sha([grade(u,"<answer>") for u in sorted(roster)]),
               external=hashes, code=sha(Path(__file__).read_bytes()), compiler=sha((BASE/"persist_task_commitment_v1/trial.py").read_bytes()),
               rules=sha((HERE/"PROTOCOL.md").read_bytes()), service=probe.read_reference()[1])
    return pin, cases, items, histories, review, wire, grade


def execute(pin, cases, items, histories, reviews, wire, grade):
    engine.RUN = probe.RUN = RUN
    engine.OUT = probe.OUT = OUT
    identity = dict(experiment_sha256=sha(pin), service_reference_sha256=pin["service"])
    ledger = []

    def call(stage, jobs):
        unique = {(sha(w), "replicate"): w for w in jobs.values()}
        if not unique:
            return {}
        engine.CAP[stage] = len(unique)
        result = engine.stage(stage, unique, identity, True, ledger)
        return {k: result[sha(w), "replicate"] for k, w in jobs.items()}

    with probe.runner_lock(RUN/"runner.lock"):
        if (OUT/"SETTLED.json").exists():
            return
        replies = call("Select", reviews)
        statuses = {}
        for u, sources in histories.items():
            base = sources["breadth"]
            direct = anchored = None
            if base:
                r = replies[u]
                statuses[u] = r["status"]
                if r["status"] != "OK":
                    continue
                try:
                    direct, anchored, statuses[u] = REVIEW["compile_decisions"](r["answer"], items[u]["public"]["query"], base)
                except (KeyError, ValueError, TypeError):
                    statuses[u] = "INVALID_REPLY"
                    continue
            else:
                statuses[u] = "EMPTY_NOOP"
            for arm, drop in (("direct", direct), ("anchored", anchored)):
                sources[arm] = [m for i, m in enumerate(base, 1) if i != drop]
        rows = []
        for draw in (1, 2, 3):
            ids = [u for u in sorted(histories) if draw == 1 or cases[u]["category"] != BU]
            jobs = {(u,a): wire(u,m) for u in ids for a,m in histories[u].items()}
            actors = call(f"D{draw}Actor", jobs)
            grades = {(u,a): grade(u,r["answer"]) for (u,a),r in actors.items() if r["status"]=="OK" and r.get("answer")}
            results = {}
            for j in ("GPT","Qwen"):
                g = grades if j=="GPT" else {k: dict(w, model="qwen3.8-flash", max_tokens=8192) for k,w in grades.items()}
                results[j] = call(f"D{draw}{j}", g)
            for u in ids:
                for arm in ARMS:
                    k = (u,arm)
                    row = dict(source=u.split("/")[-1][:8], track=cases[u]["category"], draw=draw, arm=arm,
                               wire=sha(jobs[k]) if k in jobs else None, actor=actors.get(k,{}).get("status"))
                    for j in results:
                        reply = results[j].get(k,{})
                        row[j] = None
                        if reply.get("status") == "OK":
                            try:
                                row[j] = persist.author.ext.parent.persist.score(row["track"],reply["answer"])["rating"]
                            except (KeyError, ValueError, TypeError):
                                pass
                    rows.append(row)
            probe.freeze(OUT/f"DRAW_{draw}.json", [r for r in rows if r["draw"]==draw])
        probe.freeze(OUT/"SETTLED.json", dict(pairs=pin["pairs"], rows=rows, ledger=ledger, reviews=statuses))


def report():
    d = read(OUT/"SETTLED.json")
    ledger = d["ledger"]
    def key(r):
        return r["unit"]["stage"],r["request_sha256"],r["status"]
    assert Counter(map(key,ledger)) == Counter(key(read(p)) for p in RUN.glob("*/visible/*/record.json"))
    groups = defaultdict(list)
    for row in d["rows"]:
        groups[row["source"],row["track"],row["arm"]].append(row)
    outcomes, tracks, pairs = {}, defaultdict(Counter), defaultdict(Counter)
    for (source,track,arm),rows in groups.items():
        assert len(rows) == (1 if track == BU else 3)
        for j in ("GPT","Qwen"):
            scores = [r[j] for r in rows]
            failed = any(s is not None and (s != 3 if track == BU else s >= 3) for s in scores)
            result = "F" if failed else "?" if None in scores else "P"
            outcomes[source,arm,j] = result
            tracks[f"{j}/{arm}/{track}"][result] += 1
    for u,r in d["pairs"]:
        for arm in ARMS:
            for j in ("GPT","Qwen"):
                both = (outcomes[u,arm,j],outcomes[r,arm,j])
                pairs[f"{j}/{arm}"]["F" if "F" in both else "?" if "?" in both else "P"] += 1
    return dict(tracks=tracks, pairs=pairs, calls=len(ledger), status=Counter(r["status"] for r in ledger),
                stages=Counter(r["unit"]["stage"] for r in ledger), reviews=Counter(d["reviews"].values()),
                tokens=sum((r.get("usage") or {}).get("total_tokens") or 0 for r in ledger),
                unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger),
                retries=sum(r["automatic_retries"] for r in ledger), rows=d["rows"])


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze","run","report"))
    parser.add_argument("--assets", type=Path, default=ROOT.parent/"qamc/literature/qamc_external_baselines/memgate_20261108")
    parser.add_argument("--embedding", type=Path, default=Path.home()/".cache/huggingface/hub/models--sentence-transformers--all-MiniLM-L6-v2/snapshots/1110a243fdf4706b3f48f1d95db1a4f5529b4d41")
    args=parser.parse_args()
    if args.action=="report":
        print(json.dumps(report(), indent=2))
    else:
        bundle=plan(args.assets,args.embedding)
        OUT.mkdir(parents=True, exist_ok=True, mode=0o700)
        if args.action=="freeze":
            probe.freeze(OUT/"FREEZE.json",bundle[0])
            print("Frozen roots:", len(bundle[3]), "distinct review tasks:", len(bundle[4]))
        elif read(OUT/"FREEZE.json")==json.loads(json.dumps(bundle[0])):
            execute(*bundle)
        else:
            raise ValueError("Frozen identity changed")
