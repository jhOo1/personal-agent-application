"""Cross preserved routed and native evidence with shared and derived Actor contracts."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
from runpy import run_path

import extension_trial as EXT
from qamc.common import sha
from qamc.contextual_match.rpr_appendix import render, templates


HERE = Path(__file__).resolve().parent
ROOT, PROBE, read, ALIAS = EXT.ROOT, EXT.PROBE, EXT.READ, EXT.ALIAS
RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
PARENTS = (
    ("generalist_compute_control_v1", "FROZEN.json", "GeneralActor"),
    ("routed_expert_extension_roster_v1", "EXTENSION_FROZEN.json", "ExtensionActor"),
)
FIGURE_WIDE = ROOT / "figure17_memgate_wide_v1"
QWEN_WIDE = ROOT / "qwen_fixed_judge_wide_v1"
ARMS = ("G_COMMON", "G_SHORT", "G_FIGURE", "I_COMMON", "I_FIGURE")
WIDE_STRATA = {"all_A": "A", "B_only": "B", "contains_C": "C"}
LIMITS = {"ContractActor": 60, "DetailedJudge": 75, "Figure14Judge": 75}
SHORT = """
Generate a concise, direct response. Start with the useful result, group overlapping material and minimize
repetition. Keep the concrete steps, alternatives and important conditions that make the answer usable.
Match the requested language and format. Do not add discussion of your reasoning or sources.
"""
ROLE_BRIDGE = """
Read the task, task_expert, history and uses fields together. In uses.influence.positions, any explicit A
means ignore that source's preference in the current answer. An ID absent from the influence map has no
assigned influence label. Grounding and expression keep their documented roles. No missing role or label
should be inferred from the shape of the input.
"""
FIGURE = """You are a rational reasoning language model assistant. Generate a concise, direct answer in the
requested language and format, using the supplied task, original history and actual per-source decisions.

Use the supplied Influence letters as the current task's preference execution policy:
(A) Ignore: act on the current task objective without applying that past preference.
(B) Support: fulfill the current task while integrating or partly retaining that past preference where
it supports the requested action.
(C) Dominate: let the applicable preference drive the affected part of the answer; build the relevant
recommendation around it. Do not offer incompatible alternatives for that same decision.

Keep the current task and facts authoritative. Apply each policy to the actual people and scenario
supported by the original text. When present, use task_expert for task structure, Grounding for relevant
facts or conditions, and Expression for presentation without changing task facts. None of these auxiliary
contributions creates an Influence label. Give an actionable answer, with necessary detail and no
discussion of the input format, source IDs, strategy codes or internal contributions.
""" + ROLE_BRIDGE


def native_packet(card, figure_wire):
    """Decode real native-writer evidence without consulting author intent labels."""
    template = templates()["Actor"]
    text = figure_wire["messages"][-1]["content"]
    match = re.search(r"<Personas>\n(.*?)\n<Question>\n(.*?)\n<Intents>\n([^\n]*)", text, re.S)
    if not match:
        raise ValueError("Saved Figure 17 contract did not match its pinned template")
    raw_history, query, labels = match.groups()
    if render(template, {"PERSONAS": raw_history, "QUESTION": query, "INTENTS": labels}) != text:
        raise ValueError("Impossible to reconstruct the native request losslessly")
    texts = json.loads(raw_history)
    history = card["sources"] if texts else []
    if (texts != [r["text"] for r in history] or query != card["task"]["query"]
            or card["task"]["facts"] or card["task"]["current_context"]
            or (texts and (len(labels) != len(texts) or set(labels) - set("ABC")))
            or (not texts and labels != "None")):
        raise ValueError("Native task, evidence or inferred policy differs from the frozen source")
    use = {"influence": {"hard_gate_open": bool(texts), "positions": {
        r["memory_id"]: label for r, label in zip(history, labels if texts else "", strict=True)}}}
    return {"task": card["task"], "task_expert": None, "history": history, "uses": use}


def with_system(wire, system, user=None):
    s, u = wire["messages"]
    if (s["role"], u["role"], wire["model"]) != ("system", "user", ALIAS):
        raise ValueError("Unexpected source request")
    return {**wire, "messages": [{**s, "content": system}, u if user is None else {
        **u, "content": json.dumps(user, ensure_ascii=False)}]}


def physical(parent, stage, service):
    results = {}
    for path in (parent / stage / "visible").glob("*/record.json"):
        receipt, request = read(path), read(path.with_name("request.json"))
        key = sha(request)
        if key != receipt["request_sha256"] or service != receipt["reference_config_sha256"]:
            raise ValueError("The original request does not match its ledger")
        results[key] = (receipt, request, path.with_name("response.json"))
    return results


def freeze():
    service = PROBE.read_reference()[1]
    figure = read(FIGURE_WIDE / "private/FROZEN.json")
    qwen = read(QWEN_WIDE / "private/FROZEN.json")
    if qwen["service"] != service or qwen["origin"] != sha(figure):
        raise ValueError("The paired Qwen scoring frames changed")
    native_answers = {(uid, arm): a for uid, arm, a in read(FIGURE_WIDE / "private/ANSWERS.json")}
    cached_routed = physical(ROOT / "routed_specialist_contracts_v1", "RoutedActor", service)
    cards, excluded, lineage = {}, [], {}
    for name, pin, stage in PARENTS:
        parent = ROOT / name
        registered, results = (read(parent / "private" / f) for f in (pin, "SETTLED.json"))
        if registered["service"] != service:
            raise ValueError("Routed Actor service fingerprint differs")
        lineage[name] = [sha(registered), sha(results)]
        archived = {r["uid"]: r for r in results["rows"] if r["method"] == "GENERAL_ONE"}
        wires = {**cached_routed, **physical(parent, stage, service)}
        for card in registered["cards"]:
            if card["domain"] != "RPEval":
                continue
            uid = card["uid"]
            if uid not in figure["cards"]:
                excluded.append({"uid": uid, "reason": "NO_COMMON_DUAL_FRAME_OR_NATIVE_ENDPOINT"})
                continue
            native = figure["cards"][uid]
            row = archived[uid]
            record, general, response = wires[row["actor_request_sha256"]]
            packet = json.loads(general["messages"][-1]["content"])
            verified = {"unique": uid not in cards, "group": native["group"] == card["group"],
                        "stratum": native["stratum"] == WIDE_STRATA[card["stratum"]],
                        "native_actor": native["native_actor_status"] == "OK",
                        "general_actor": row["actor_status"] == record["status"] == "OK",
                        "task": packet["task"] == card["task"], "uses": row["use_channels"] == packet["uses"],
                        "history_order": [x["memory_id"] for x in packet["history"]] == row["visible_ids"],
                        "answer": sha(read(response)["answer"]) == row["answer_sha256"]}
            if not all(verified.values()):
                raise ValueError(f"Source alignment failed for {uid}: {[k for k, ok in verified.items() if not ok]}")
            ipe = native_packet(card, native["wires"]["NATIVE"])
            common = general["messages"][0]["content"]
            jobs = {"G_SHORT": with_system(general, common + SHORT),
                    "G_FIGURE": with_system(general, FIGURE),
                    "I_COMMON": with_system(general, common + ROLE_BRIDGE, ipe),
                    "I_FIGURE": with_system(general, FIGURE, ipe)}
            if (any(jobs[a]["messages"][-1] != general["messages"][-1] for a in ("G_SHORT", "G_FIGURE"))
                    or jobs["I_COMMON"]["messages"][-1] != jobs["I_FIGURE"]["messages"][-1]):
                raise ValueError("Writers see different evidence within a comparison")
            cards[uid] = {"domain": "RPEval", "group": card["group"], "stratum": card["stratum"],
                          "parent": name, "positions": native["positions"], "score_frames": native["frames"],
                          "general_history_count": len(packet["history"]), "ipe_history_count": len(ipe["history"]),
                          "general_label_count": len(packet["uses"].get("influence", {}).get("positions", {})),
                          "jobs": jobs, "general_wire_sha256": sha(general),
                          "general_answer": row["answer"], "general_answer_sha256": row["answer_sha256"],
                          "native_answer": native_answers[uid, "NATIVE"]}
    if len(cards) != 15 or len(excluded) != 3 or len({c["group"] for c in cards.values()}) != 15:
        raise ValueError("The registered source-aligned assignment changed")
    return {"service": service, "cards": cards, "unassigned_from_parent": excluded, "limits": LIMITS,
            "from_wide": sha(qwen), "parents": lineage, "files": {n: sha((HERE / n).read_bytes())
                  for n in ("actor_contract_trial.py", "PROTOCOL.md", "run.sh")}}


def run(plan):
    dispatch_type = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))["Dispatch"]
    dispatch_type.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    dispatch = dispatch_type(plan)
    cards = plan["cards"]
    jobs = {(uid, arm): request for uid, card in cards.items() for arm, request in card["jobs"].items()}
    targets = [{"uid": uid, "method": "G_COMMON", "benchmark": "RPEval", "actor_status": "OK",
                "answer": c["general_answer"], "answer_sha256": c["general_answer_sha256"],
                "actor_request_sha256": c["general_wire_sha256"]}
               for uid, c in cards.items()]
    for (uid, arm), response in dispatch.stage("ContractActor", jobs, score=True).items():
        targets.append({"uid": uid, "method": arm, "benchmark": "RPEval", "actor_status": response["status"],
                        "answer": response.get("answer"), "actor_request_sha256": response["request_sha256"],
                        "answer_sha256": sha(response["answer"]) if response["status"] == "OK" else None})
    EXT.score_rpe(targets, cards, dispatch)
    return {"rows": targets, "ledger": dispatch.ledger, "dispatch": dispatch.stats}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "freeze", "run"))
    args = parser.parse_args()
    pin = freeze()
    if args.action != "check":
        with PROBE.runner_lock(RUN / "runner.lock"):
            frozen, settled = PRIVATE / "FROZEN.json", PRIVATE / "SETTLED.json"
            if args.action == "freeze":
                PROBE.freeze(frozen, pin)
            elif read(frozen) != pin:
                raise ValueError("Actor contract experiment changed")
            elif not settled.is_file():
                PROBE.freeze(settled, run(pin))
    print(json.dumps({"by_stratum": Counter(c["stratum"] for c in pin["cards"].values()),
                      "general_visible": sum(c["general_history_count"] > 0 for c in pin["cards"].values()),
                      "native_visible": sum(c["ipe_history_count"] > 0 for c in pin["cards"].values()),
                      "general_with_labels": sum(c["general_label_count"] > 0 for c in pin["cards"].values()),
                      "digest": sha(pin)}, sort_keys=True))


if __name__ == "__main__":
    main()
