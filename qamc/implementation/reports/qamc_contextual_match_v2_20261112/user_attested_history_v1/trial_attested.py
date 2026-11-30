"""Evaluate user-attested dialogue evidence with native writers and graders."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
from runpy import run_path

from attested_history import figure17_view
from qamc.common import canonical, sha
from qamc.contextual_match.rpr_appendix import templates
from value_alias_support import CROSSOVER, ENGINE, PROBE, data


HERE = Path(__file__).resolve().parent
RUN = data.ROOT / HERE.name
PRIVATE = RUN / "private"
FIGURE = run_path(str(HERE.parent / "rpe_figure17_coverage_v1/trial.py"))
TARGETS = {"024", "037", "070", "094", "099", "127", "142", "147"}
TRACKS = (data.DETAILED, data.FIGURE14)
KIMI = "kimi-k2.6"


def prepare():
    service = PROBE.read_reference()[1]
    pool, _ = data.rpe_cards(service)
    rpe = data.READ(data.ROOT / "rpe_figure17_coverage_v1/private/PLAN.json")["cards"]
    prior = data.ROOT / "kimi_native_writer_route_v1/quality/private"
    old_kimi = {r["uid"]: r for r in data.READ(prior / "SETTLED.json")}
    if data.READ(prior / "FROZEN.json")["service"] != service:
        raise ValueError("Kimi comparator service changed")
    selected = [r for r in pool if "/implicit/" in r["uid"] and r["uid"].split("/")[-1] in TARGETS]
    if len(selected) != 8 or len({r["group"] for r in selected}) != 7:
        raise ValueError("unexpected source allocation")
    cards = {}
    for row in selected:
        uid = row["uid"]
        wire, removed = figure17_view(rpe[uid], FIGURE["actor_pair"], templates()["Actor"])
        if not sum(removed.values()) or wire == row["writer"]:
            raise ValueError("no writer evidence change")
        base = {track: CROSSOVER["score"](
            {"status": "OK", "answer": row["reference"]["raw"][track]}, row["positions"], track)
            for track in TRACKS}
        card = {**row, "projected": wire, "removed": removed, "qwen_grade": base}
        old = old_kimi.get(uid)
        if old:
            if (old["writer_status"] != "OK" or old["reference_sha256"] != sha(row["writer"])
                    or old["candidate_request_sha256"] != sha(dict(row["writer"], model=KIMI))):
                raise ValueError("Kimi archive is not an exact full writer comparator")
            card["kimi"] = old
        cards[uid] = card
    if sum("kimi" in c for c in cards.values()) != 4:
        raise ValueError("expected four exact Kimi comparators")
    return {"service": service, "cards": cards, "caps": {"actor": 12, "judge": 24},
            "files": {f: sha((HERE / f).read_bytes()) for f in
                      ("attested_history.py", "trial_attested.py", "run.sh", "PROTOCOL.md")}}


def run(pin):
    PROBE.RUN = ENGINE.RUN = RUN
    PROBE.OUT = ENGINE.OUT = PRIVATE
    ENGINE.CAP = {}
    unique = CROSSOVER["unique_stage"]
    unique.__globals__.update(RUN=RUN, PRIVATE=PRIVATE, CAPS=ENGINE.CAP)
    ident = {"experiment_sha256": sha(pin), "service_reference_sha256": pin["service"]}
    ledger, cache = [], {}
    cards = pin["cards"]
    with PROBE.runner_lock(RUN / "runner.lock"):
        PROBE.freeze(PRIVATE / "FROZEN.json", pin)

        def call(name, jobs):
            groups = defaultdict(dict)
            for key, request in jobs.items():
                groups[request["model"], request["temperature"], request["max_tokens"]][key] = request
            result = {}
            for i, (_, group) in enumerate(sorted(groups.items())):
                tag = f"{name}_{i}"
                ENGINE.CAP[tag] = len(group)
                result.update(unique(tag, group, ident, ledger, cache))
            return result

        jobs = {(u, "QWEN"): c["projected"] for u, c in cards.items()}
        jobs.update({(u, "KIMI"): dict(c["projected"], model=KIMI)
                     for u, c in cards.items() if "kimi" in c})
        if len(jobs) != pin["caps"]["actor"]:
            raise ValueError("wrong writer allocation")
        outputs = call("Actor", jobs)
        judging = {track: {key: data.judge_wire_for(cards[key[0]]["judges"][track], reply["answer"])
                           for key, reply in outputs.items() if reply["status"] == "OK" and reply.get("answer")}
                   for track in TRACKS}
        if sum(map(len, judging.values())) > pin["caps"]["judge"]:
            raise ValueError("grading cap exceeded")
        grades = {track: call(track, requests) for track, requests in judging.items()}
        rows = []
        for (uid, model), reply in outputs.items():
            card = cards[uid]
            rows.append({"uid": uid, "group": card["group"], "model_arm": model,
                         "positions": card["positions"], "stratum": card["stratum"], "removed": card["removed"],
                         "writer_status": reply["status"], "answer": reply.get("answer"),
                         "reference": card["qwen_grade"] if model == "QWEN" else card["kimi"]["candidate"],
                         "projected": {track: CROSSOVER["score"](r[uid, model], card["positions"], track)
                                       for track, r in grades.items() if (uid, model) in r}})
        PROBE.freeze(PRIVATE / "SETTLED.json", rows)
        records = [data.READ(f) for f in RUN.glob("*/visible/*/record.json")]
        counts = {"statuses": Counter(r["status"] for r in records), "physical_calls": len(records),
                  "reported_tokens": sum((r.get("usage") or {}).get("total_tokens") or 0 for r in records),
                  "unknown_usage": sum((r.get("usage") or {}).get("total_tokens") is None for r in records),
                  "retries": sum(r["automatic_retries"] for r in records), "receipt_reuse": cache}
        PROBE.freeze(PRIVATE / "ACCOUNTS.json", counts)
        print(canonical(counts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("preflight", "run"))
    args = parser.parse_args()
    plan = prepare()
    if args.mode == "preflight":
        print(canonical({"digest": sha(plan), "caps": plan["caps"], "cases": {
            u: sum(c["removed"].values()) for u, c in plan["cards"].items()}}))
    else:
        PRIVATE.mkdir(mode=0o700, parents=True, exist_ok=True)
        run(plan)
