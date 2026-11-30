"""Real rank/Actor backbone crossing under the existing exposed RPEval protocol."""
import argparse
from collections import Counter, defaultdict
from dataclasses import replace
import json
from pathlib import Path
from runpy import run_path

from qamc.common import parse_object, sha
from qamc.contextual_match.rpr_appendix import templates
from qamc.transport_helpers import read_reference
from proposals.qamc_rpreasoner_paper.engine import rankings
from qamc_rpeval_formal_multi_run import DATA_OUT, assets, initial_bodies, legacy, task_for
from value_alias_support import CROSSOVER, ENGINE, PROBE, data


HERE = Path(__file__).resolve().parent
RUN = data.ROOT / HERE.name
PRIVATE = RUN / "private"
SOURCE = data.ROOT / "rpe_figure17_coverage_v1"
FIGURE = run_path(str(HERE.parent / "rpe_figure17_coverage_v1/trial.py"))
MODELS = {"Q": "qwen3.8-flash", "K": "kimi-k2.6"}
ARMS = ("QQ", "QK", "KQ", "KK")
ESTIMATORS = ("RPR_MLE", "RPR_IPE")
TRACKS = (data.DETAILED, data.FIGURE14)
WITNESSES = ("explicit/008", "explicit/129", "implicit/094", "implicit/142", "implicit/070")
PRIMARY = "KQ"


def old_pool(service):
    source = data.READ(SOURCE / "private/PLAN.json")
    if source["service"] != service:
        raise ValueError("The Figure 17 comparison service changed")
    cases = {r["uid"]: r for r in data.READ(DATA_OUT / "PLAN.json")["cases"]
             if r["independent_confirmation"] is False}
    rows = {}
    for wave in sorted(SOURCE.glob("Wave*")):
        saved = data.READ(wave / "private/SETTLED.json")
        answers = {uid: answer for uid, method, answer in saved["answers"] if method == "FIGURE17"}
        graders = {track: data.response_catalog(wave, track, service) for track in TRACKS}
        for row in saved["report"]["rows"]:
            uid = row["uid"]
            result = row["methods"]["FIGURE17"]
            if (result["actor_status"] != "OK" or uid not in cases
                    or any((uid, "FIGURE17") not in catalogue for catalogue in graders.values())):
                continue
            old = answers[uid]
            if sha(old) != result["answer_sha256"]:
                raise ValueError("Historical Actor answer mismatch")
            native = source["cards"][uid]
            try:
                frames = {t: data.template_from(graders[t][uid, "FIGURE17"]["wire"], old) for t in TRACKS}
            except ValueError:
                continue
            rows[uid] = {"uid": uid, "group": native["group"], "stratum": native["stratum"],
                         "old_open": native["history_open"], "positions": native["positions"],
                         "writer": native["wires"]["FIGURE17"], "frames": frames,
                         "archive": {t: graders[t][uid, "FIGURE17"]["answer"] for t in TRACKS},
                         "case": cases[uid]}
    return rows


def take(pool):
    picked = {}
    for suffix in WITNESSES:
        found = [r for uid, r in pool.items() if uid.endswith("/" + suffix)]
        if len(found) != 1:
            raise ValueError("Missing exact mechanism witness: " + suffix)
        picked[found[0]["uid"]] = found[0]
    used = {r["group"] for r in picked.values()}
    share = [r for r in picked.values() if r["uid"].endswith(("/implicit/142", "/implicit/070"))]
    if len(used) != 4 or len(share) != 2 or len({r["group"] for r in share}) != 1:
        raise ValueError("Frozen witness pairing changed")
    ordered = sorted(pool.values(), key=lambda r: sha(["rank-actor-cross-panel", r["group"], r["uid"]]))
    for label in "ABC":
        for row in ordered:
            if sum(r["stratum"] == label for r in picked.values()) >= 6:
                break
            if row["stratum"] == label and row["group"] not in used:
                picked[row["uid"]] = row
                used.add(row["group"])
    # The paired mechanism witnesses belong to one source; add one other
    # unopened source where available without changing the six-task strata floor.
    if len(used) < 18:
        reserve = next(r for r in ordered if not r["old_open"] and r["group"] not in used)
        picked[reserve["uid"]] = reserve
        used.add(reserve["group"])
    if len(used) != 18 or len(picked) != 19:
        raise ValueError("Expected 18 distinct development source groups")
    return picked


def public_task(card):
    task = task_for(card["case"])
    # Preserve the author's uniform tie semantics with a reproducible seed
    # independent of benchmark identifiers and evaluation fields.
    return replace(task, uid=sha(["rank-actor-cross-public-task", task.payload()]))


def prepare():
    service = read_reference()[1]
    route = data.ROOT / "kimi_native_writer_route_v1/private"
    qualify = data.READ(route / "SETTLED.json")
    if not qualify["qualified"] or data.READ(route / "FROZEN.json")["service"] != service:
        raise ValueError("Existing Kimi route qualification does not carry over")
    cards = take(old_pool(service))
    for uid, row in cards.items():
        task = public_task(row)
        if row["positions"] != len(task.memories):
            raise ValueError("Task/position alignment drift")
        row["estimator_requests"] = dict(initial_bodies(task, "RPR_PAPER_FULL"))
        if set(row["estimator_requests"]) != set(ESTIMATORS):
            raise ValueError("Original estimator contract changed")
        for wire in row["estimator_requests"].values():
            if wire["model"] != MODELS["Q"] or uid in json.dumps(wire, ensure_ascii=False):
                raise ValueError("Unexpected estimator/base identity or leaked identifier")
    return {"cards": cards, "service": service, "qualified_writer_probe": sha(qualify),
            "code": {f: sha((HERE / f).read_bytes()) for f in ("study.py", "PROTOCOL.md", "run.sh")}}


def decode(task, raw):
    blob = parse_object(raw)
    for row in blob.get("rankings", []):
        order = row.get("order")
        if isinstance(order, list) and all(isinstance(x, str) and len(x) == 1 for x in order):
            order = "".join(order)
        if isinstance(order, str):
            row["order"] = "".join(order.split()).upper()
    orders = rankings(task, blob)
    return blob, orders, parse_object(raw) != blob


def compose(card, submitted):
    task = public_task(card)
    if any(submitted[r]["status"] != "OK" for r in ESTIMATORS):
        return {"status": "ESTIMATOR_UNAVAILABLE"}
    try:
        mle, _, norm_mle = decode(task, submitted["RPR_MLE"]["answer"])
        ipe, ipe_order, norm_ipe = decode(task, submitted["RPR_IPE"]["answer"])
        native = legacy.rpr.generator_request(task, assets()[3], mle, ipe)
    except (AttributeError, KeyError, ValueError, TypeError):
        return {"status": "RANKING_INVALID"}
    opened = any(order[0] == "C" for order in ipe_order.values())
    writer = FIGURE["actor_pair"](native["request"], opened, templates()["Actor"])["FIGURE17"]
    policy = "".join(item["policy"] for item in native["view"]["preference_use_policy"])
    return {"status": "OK", "opened": opened, "policy": policy,
            "normalized": [norm_mle, norm_ipe], "writer": writer}


class Dispatch:
    def __init__(self, plan):
        self.service = plan["service"]
        self.identity = {"experiment_sha256": sha(plan), "service_reference_sha256": self.service}
        self.ledger = []
        PROBE.RUN = ENGINE.RUN = RUN
        PROBE.OUT = ENGINE.OUT = PRIVATE
        ENGINE.CAP = {}

    def stage(self, tag, wires, reuse=None):
        if not wires:
            return {}
        chosen = {}
        link = {}
        for key, wire in wires.items():
            # Actor sampling is independent across source roots, whereas
            # identical score requests share their deterministic billing unit.
            fingerprint = (sha(wire), key[0] if reuse != "score" else "")
            chosen.setdefault(fingerprint, key)
            link[key] = chosen[fingerprint]
        first = {key: wires[key] for key in chosen.values()}
        cached = {}
        if reuse == "score":
            path = PRIVATE / f"{tag}_ARCHIVE.json"
            if not path.exists():
                inherited = CROSSOVER["find_matching_service"](first, self.service)
                PROBE.freeze(path, [[*key, value] for key, value in inherited.items()])
            cached = {(uid, arm): row for uid, arm, row in data.READ(path)}
            if any(row["request_sha256"] != sha(first[key]) for key, row in cached.items()):
                raise ValueError("Score reuse evidence changed")
        missing = {key: wire for key, wire in first.items() if key not in cached}
        ENGINE.CAP[tag] = len(missing)
        fresh = ENGINE.stage(tag, missing, self.identity, True, self.ledger) if missing else {}
        merged = cached | fresh
        return {key: merged[parent] for key, parent in link.items()}


def run(plan):
    cards = plan["cards"]
    dispatch = Dispatch(plan)
    estimates = {}
    for role in ESTIMATORS:
        for code, alias in MODELS.items():
            estimates[code, role] = dispatch.stage(code + role, {
                (uid, role): dict(card["estimator_requests"][role], model=alias)
                for uid, card in cards.items()})
    compiled = {(uid, code): compose(card, {role: estimates[code, role][uid, role] for role in ESTIMATORS})
                for uid, card in cards.items() for code in MODELS}
    PROBE.freeze(PRIVATE / "COMPILED.json", [[*key, row] for key, row in compiled.items()])
    actors = {}
    wire_hashes = {}
    for model, alias in MODELS.items():
        wires = {(uid, inference + model): dict(c["writer"], model=alias)
                 for (uid, inference), c in compiled.items() if c["status"] == "OK"}
        actors.update(dispatch.stage("Actor" + model, wires, reuse="actor"))
        wire_hashes.update({key: sha(wire) for key, wire in wires.items()})
    answers = {key: row["answer"] for key, row in actors.items()
               if row["status"] == "OK" and row.get("answer")}
    PROBE.freeze(PRIVATE / "ANSWERS.json", [[*key, answer, wire_hashes[key]]
                                            for key, answer in answers.items()])
    grades = {track: dispatch.stage(track, {
        key: data.judge_wire_for(cards[key[0]]["frames"][track], answer)
        for key, answer in answers.items()}, reuse="score") for track in TRACKS}
    rows = []
    for uid, card in cards.items():
        row = {k: card[k] for k in ("uid", "group", "stratum", "positions", "old_open")}
        row["estimation"] = {code: {k: v for k, v in compiled[uid, code].items() if k != "writer"}
                             for code in MODELS}
        row["arms"] = {arm: {
            "actor": actors.get((uid, arm), {}).get("status", "UNISSUED"),
            "wire": wire_hashes.get((uid, arm)),
            "scores": {track: CROSSOVER["score"](grades[track][uid, arm], card["positions"], track)
                       if (uid, arm) in grades[track] else None for track in TRACKS},
        } for arm in ARMS}
        row["archive"] = {t: CROSSOVER["score"]({"status": "OK", "answer": a}, card["positions"], t)
                           for t, a in card["archive"].items()}
        rows.append(row)
    PROBE.freeze(PRIVATE / "SETTLED.json", {"rows": rows, "ledger": dispatch.ledger})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "run"))
    args = parser.parse_args()
    PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    with PROBE.runner_lock(RUN / "runner.lock"):
        marker = PRIVATE / "FROZEN.json"
        if args.action == "freeze":
            plan = prepare()
            PROBE.freeze(marker, plan)
            print({"fingerprint": sha(plan), "tasks": len(plan["cards"]),
                   "strata": dict(Counter(r["stratum"] for r in plan["cards"].values())),
                   "old_open": sum(r["old_open"] for r in plan["cards"].values())})
        else:
            plan = data.READ(marker)
            if (plan["service"] != read_reference()[1] or any(
                    sha((HERE / f).read_bytes()) != h for f, h in plan["code"].items())):
                raise ValueError("Frozen code or service changed")
            run(plan)


if __name__ == "__main__":
    main()
