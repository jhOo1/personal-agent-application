"""Blindly compare actual use, task delivery and unsupported claims on the fixed primary pair."""
import argparse
from collections import Counter
import json
from runpy import run_path

from qamc.common import canonical, sha
from actor_contract_trial import ALIAS, HERE, PARENTS, PRIVATE, PROBE, ROOT, RUN, read


UPSTREAM = HERE.parent / "rpe_behavior_evidence_bridge_v2"
METHODS = ("G_COMMON", "G_FIGURE")
MASKED = run_path(str(UPSTREAM / "audit.py"))
match = run_path(str(UPSTREAM / "summarize.py"))["match"]
REVIEW_RUN = RUN.with_name(RUN.name + "_behavior")
OUT = REVIEW_RUN / "private"
STAGE = "ActionReview"
LIMITS = {STAGE: 15}


def prepare():
    trial = read(PRIVATE / "FROZEN.json")
    original = {}
    for name, filename, _ in PARENTS:
        prior = read(ROOT / name / "private" / filename)
        if trial["parents"][name][0] != sha(prior):
            raise ValueError("Original fixed history changed")
        original.update({x["uid"]: x for x in prior["cards"] if x["uid"] in trial["cards"]})
    author = {r["uid"]: r["labels"] for r in read(
        HERE.parent / "ipe_c_two_endpoint_completion_v1/RESULTS.json")["rows"] if r["uid"] in trial["cards"]}
    cards = {}
    for uid, r in trial["cards"].items():
        inputs = original[uid]
        policy = author.get(uid)
        if not policy or len(policy) != r["positions"] or len(inputs["sources"]) != r["positions"]:
            raise ValueError("The diagnostic history or evaluation-only label is unavailable")
        visible = json.loads(r["jobs"]["G_FIGURE"]["messages"][-1]["content"])["history"]
        arms = sorted(METHODS, key=lambda a: sha(["fixed-mask-actor-transfer", uid, a]))
        cards[uid] = {"pair": dict(zip(("V1", "V2"), arms, strict=True)),
                      "task": inputs["task"], "original": inputs["sources"],
                      "visible_ids": [m["memory_id"] for m in visible], "labels": policy,
                      "group": r["group"], "stratum": r["stratum"]}
    return {"cards": cards, "service": trial["service"], "trial": sha(trial), "limits": LIMITS,
            "method_sha256": sha(MASKED["PROMPT"]), "code": sha((HERE / "review_actions.py").read_bytes())}


def run(pin):
    terminal = read(PRIVATE / "SETTLED.json")
    wanted = {(r["uid"], r["method"]): r for r in terminal["rows"] if r["method"] in METHODS}
    jobs, drafted = {}, {}
    for uid, card in pin["cards"].items():
        if any(wanted[uid, a]["actor_status"] != "OK" for a in METHODS):
            continue
        drafts = {v: wanted[uid, a]["answer"] for v, a in card["pair"].items()}
        if any(sha(drafts[v]) != wanted[uid, a]["answer_sha256"] for v, a in card["pair"].items()):
            raise ValueError("Unexpected answer in blind comparison")
        data = {**card["task"], "history": [r["text"] for r in card["original"]], "answers": drafts}
        jobs[uid, "MASKED"] = {"model": ALIAS, "temperature": 0, "max_tokens": 4096, "stream": True,
                               "stream_options": {"include_usage": True}, "messages": [
                                   {"role": "system", "content": MASKED["PROMPT"]},
                                   {"role": "user", "content": canonical(data)}]}
        drafted[uid] = drafts
    dispatch_type = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))["Dispatch"]
    dispatch_type.__init__.__globals__.update(RUN=REVIEW_RUN, PRIVATE=OUT)
    dispatch = dispatch_type(pin)
    results = {}
    for (uid, _), reply in dispatch.stage(STAGE, jobs, score=True).items():
        card = pin["cards"][uid]
        calibrated, checks = MASKED["decode"](reply, drafted[uid], len(card["labels"]))
        results[uid] = {"primitives": {card["pair"][side]: r for side, r in calibrated.items()},
                        "checks": checks, "response_status": reply["status"]}
    return {"results": results, "accounting": dispatch.ledger, "status": dispatch.stats}


def summarize(pin, settlement):
    groups = {k: Counter() for k in ("all", "exposed", "hidden", "A", "B", "C")}
    status, parse_counts, quality = Counter(), Counter(), Counter()
    for uid, card in pin["cards"].items():
        row = settlement["results"].get(uid)
        for i, label in enumerate(card["labels"]):
            visible = card["original"][i]["memory_id"] in card["visible_ids"]
            for cut in ("all", label, "exposed" if visible else "hidden"):
                groups[cut]["assigned"] += 1
        if not row:
            status["MISSING_WRITER"] += 1
            continue
        status[row["response_status"]] += 1
        parse_counts.update(row["checks"])
        value = row["primitives"]
        if not all(a in value for a in METHODS):
            continue
        quality["paired"] += 1
        for a in METHODS:
            quality[f"{a}_delivery_{value[a]['delivery']}"] += 1
            quality[f"{a}_factuality_{value[a]['factuality']}"] += 1
        for i, label in enumerate(card["labels"]):
            visible = card["original"][i]["memory_id"] in card["visible_ids"]
            pair = [match(label, value[m]["effects"][i]) for m in METHODS]
            for cut in ("all", label, "exposed" if visible else "hidden"):
                group = groups[cut]
                if None in pair:
                    group["unresolved_with_pair"] += 1
                    continue
                group["determinate"] += 1
                for a, verdict in zip(METHODS, pair, strict=True):
                    group[f"{a}_consistent"] += int(verdict)
                group["candidate_only"] += int(pair == [False, True])
                group["original_only"] += int(pair == [True, False])
    ledger = settlement["accounting"]
    return {"assigned": len(pin["cards"]), "comparison": groups, "delivery_and_grounding": quality,
            "resolved_calls": status, "contract_checks": parse_counts, "dispatch": settlement["status"],
            "physical_calls": len(ledger), "tokens": sum((r.get("usage") or {}).get("total_tokens") or 0 for r in ledger),
            "unknown_usage": sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "run", "report"))
    action = parser.parse_args().action
    proposed = prepare()
    with PROBE.runner_lock(REVIEW_RUN / "runner.lock"):
        pin, settled = OUT / "FROZEN.json", OUT / "SETTLED.json"
        if action == "freeze":
            PROBE.freeze(pin, proposed)
            print(json.dumps({"digest": sha(proposed), "tasks": len(proposed["cards"])}))
            return
        if read(pin) != proposed:
            raise ValueError("The frozen diagnostic scope changed")
        if action == "run" and not settled.is_file():
            PROBE.freeze(settled, run(proposed))
        print(json.dumps(summarize(proposed, read(settled)), sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
