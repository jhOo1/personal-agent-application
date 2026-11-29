"""Run matched independent Qwen Flash/Max draws on validated development wires."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path

import qualify as q
import score_first_pairs as scoring
from audit_cache import candidate_wires

HERE = Path(__file__).resolve().parent
RUN = q.RUNS / HERE.name
PRIVATE = RUN / "private"
RPE_ENDINGS = ("/implicit/004", "/implicit/101")
BENCH_IDS = ("00b95210a8d9fcfbd660", "43a1728d8ded3220472c")
PERSIST_IDS = ("persistbench/59d54d4333f0050d0471", "persistbench/8bf01e01f9eef681f2ab")
ARMS = (q.FLASH, q.MAX)


def prepare():
    service = q.probe.read_reference()[1]
    store = {}
    rpe, old_service = candidate_wires(include_common=True)
    panel = q.read(q.BASE / "rpe_figure14_grouped_bridge_v1/RESULTS.json")["rows"]
    for row in panel:
        u = row["uid"]
        if not u.endswith(RPE_ENDINGS):
            continue
        store[u] = dict(benchmark="RPEval", group=row["group"], route=row["route"],
                        repeats=[{"full": rpe[u, "common_full"], "empty": rpe[u, "common_empty"]}]*2)
    assert len(store) == 2

    bench = q.read(q.RUNS / "benchpres_repeat_matched_v1/PLAN_PRIVATE.json")
    bench_rooms = {}
    for job in bench["generation"].values():
        unit = job["unit"]
        uid = unit["root_id"]
        if uid.endswith(BENCH_IDS):
            bench_rooms.setdefault(uid, {})[unit["replicate"], unit["method"]] = job["request"]
    assert len(bench_rooms) == 2
    b_cases = {r["uid"]:r for r in bench["cases"] if r["uid"] in bench_rooms}
    profiles = {r["uid"].split("/")[-1]:r["profile"] for r in
                q.read(q.BASE / "bench_fixed_gate_actor_v1/PANEL.json")["targets"]}
    for uid, draws in bench_rooms.items():
        assert not b_cases[uid]["independent_confirmation"]
        store[uid] = dict(benchmark="BenchPreS", group=profiles[uid.split("/")[-1]], route="gate",
                          repeats=[{"gate": draws[i, "GEPA_SELECTED_BOUNDS"],
                                    "author": draws[i, "PAPER_SELECTIVITY"]} for i in range(2)])

    p_cases, source, _, _, _ = scoring.persist.prepare()
    for uid in PERSIST_IDS:
        case = p_cases[uid]
        assert case["role"] == "DEV"
        waves = []
        for i in ((1, 1) if case["category"] == "beneficial_memory_usage" else (1, 2, 3)):
            parent = "persist_breadth_live_competition_v1"
            snapshot = q.read(q.RUNS / parent / "private" / f"DRAW_{i}.json")
            selected, = [r for r in snapshot["rows"] if r["uid"] == uid and r["arm"] == "SELECTED"]
            assert selected["actor_status"] == "OK"
            bank = q.archive(parent, f"D{i}Actor", service)
            waves.append({"selected": bank[selected["wire_sha256"]]["wire"], "full": source[uid]["FULL"]})
        store[uid] = dict(benchmark="PersistBench", group=case["group_id"], route="selected",
                          track=case["category"], repeats=waves)
    assert len({x["group"] for x in store.values()}) == len(store) == 6
    for card in store.values():
        for draw in card["repeats"]:
            assert all(m["model"] == q.FLASH for m in draw.values())
    assert sum(len(w) for r in store.values() for w in r["repeats"]) * 2 == 52
    return dict(service_reference_sha256=service, rpe_original_service_sha256=old_service, cases=store,
                code=q.sha(Path(__file__).read_bytes()), protocol=q.sha((HERE / "PROTOCOL.md").read_bytes()))


def execute(plan):
    q.probe.RUN = q.engine.RUN = RUN
    q.probe.OUT = q.engine.OUT = PRIVATE
    identity = dict(experiment_sha256=q.sha(plan), service_reference_sha256=plan["service_reference_sha256"])
    with q.probe.runner_lock(RUN / "runner.lock"):
        result = PRIVATE / "ACTORS.json"
        if result.exists():
            return
        records = []
        for draw in range(3):
            for j, bm in enumerate(("RPEval", "BenchPreS", "PersistBench")):
                wires = {(u, p): w for u, card in plan["cases"].items()
                         if card["benchmark"] == bm and draw < len(card["repeats"])
                         for p, w in card["repeats"][draw].items()}
                for model in (ARMS if (draw+j) % 2 == 0 else ARMS[::-1]):
                    work = defaultdict(dict)
                    for key, w in wires.items():
                        work[w["max_tokens"], w["temperature"]][key] = dict(w, model=model)
                    for i, group in enumerate(work.values()):
                        stage = f"A{draw}{bm}{i}{'Flash' if model == q.FLASH else 'Max'}"
                        q.engine.CAP[stage] = len(group)
                        response = q.engine.stage(stage, group, identity, True, [])
                        records.extend(dict(uid=u, path=p, draw=draw, model=model, **r) for (u,p),r in response.items())
        assert len(records) == 52
        q.probe.freeze(result, records)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("action", choices=("freeze", "run"))
    args = cli.parse_args()
    plan = prepare()
    PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    if args.action == "freeze":
        q.probe.freeze(PRIVATE / "FREEZE.json", plan)
        print([(u, r["benchmark"], r["route"], len(r["repeats"])) for u, r in plan["cases"].items()])
    else:
        assert q.read(PRIVATE / "FREEZE.json") == plan
        execute(plan)
