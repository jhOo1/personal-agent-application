"""Find original fixed-evidence pairs with separately exchangeable role decisions."""
import argparse
from collections import Counter
import json
from pathlib import Path

from qamc.common import sha


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2] / "runs" / HERE.parent.name
GENERAL = ROOT / "generalist_compute_control_v1"
INDEPENDENT = ROOT / "routed_specialist_contracts_v1"
PHASES = ((GENERAL, "GeneralActor", "GENERAL_ONE"),
          (INDEPENDENT, "RoutedActor", "INDEPENDENT_MEMORY_ROUTE"))
CAP = 12


def read(path):
    return json.loads(path.read_bytes())


def physical_wires(service):
    wires = {}
    for root, stage, _ in PHASES:
        for p in (root / stage / "visible").glob("*/record.json"):
            record = read(p)
            wire = read(p.with_name("request.json"))
            digest = sha(wire)
            if digest != record["request_sha256"] or service != record["reference_config_sha256"]:
                raise ValueError("A saved Actor wire did not match its service or input")
            wires[digest] = wire
    return wires


def packet(wire):
    return json.loads(wire["messages"][-1]["content"])


def replace_uses(wire, uses):
    payload = {**packet(wire), "uses": uses}
    return {**wire, "messages": [*wire["messages"][:-1],
                               {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}]}


def visible(uses):
    return {mid for lane, value in uses.items() for mid in (value["positions"] if lane == "influence" else value)}


def prepare():
    pin = read(GENERAL / "private/FROZEN.json")
    wires = physical_wires(pin["service"])
    index = {}
    for root, _, method in PHASES:
        index.update({(row["uid"], method): row["actor_request_sha256"]
                      for row in read(root / "private/SETTLED.json")["rows"]
                      if row["method"] == method and row["actor_status"] == "OK"})
    cases, held = [], Counter()
    for c in pin["cards"]:
        uid = c["uid"]
        ga, ia = (index.get((uid, method)) for _, _, method in PHASES)
        if ga not in wires or ia not in wires:
            held["no_exact_endpoints"] += 1
            continue
        g, i = wires[ga], wires[ia]
        a, b = packet(g), packet(i)
        if replace_uses(g, a["uses"]) != g or replace_uses(i, b["uses"]) != i:
            raise ValueError("The Actor wire is not in the original payload format")
        if (g["messages"][:-1] != i["messages"][:-1]
                or {k: v for k, v in g.items() if k != "messages"}
                != {k: v for k, v in i.items() if k != "messages"}
                or any(a[k] != b[k] for k in ("task", "task_expert", "history"))):
            held["original_evidence_or_actor_differs"] += 1
            continue
        source_ids = {h["memory_id"] for h in a["history"]}
        effect_a, effect_b = a["uses"], b["uses"]
        other = [k for k in c["active"] if k != "influence"]
        if (effect_a.get("influence") == effect_b.get("influence")
                or all(effect_a.get(k) == effect_b.get(k) for k in other)):
            held["fewer_than_two_decision_factors_differ"] += 1
            continue
        alternatives = {}
        for label, only_influence in (("INFLUENCE_ONLY", True), ("OTHER_ROLES", False)):
            merged = {}
            for lane in c["active"]:
                source = effect_b if (lane == "influence") == only_influence else effect_a
                if lane in source:
                    merged[lane] = source[lane]
            if visible(merged) != source_ids:
                break
            alternatives[label] = replace_uses(g, merged)
        if len(alternatives) != 2:
            held["hybrid_would_change_raw_exposure"] += 1
            continue
        cases.append({"uid": uid, "domain": c["domain"], "group": c["group"], "stratum": c["stratum"],
                      "endpoints": {"GENERAL_ONE": ga, "INDEPENDENT_K": ia}, "alternatives": alternatives})
    distinct = {sha(w) for c in cases for w in c["alternatives"].values()}
    result = {"service": pin["service"], "cases": cases, "cap": CAP, "code_sha256": sha(Path(__file__).read_bytes())}
    return result, {"cases": Counter(c["domain"] for c in cases), "excluded": held,
                    "actor_wires": len(distinct), "new_actor_wires": len(distinct - wires.keys()),
                    "candidate_sha256": sha(result)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--save", action="store_true")
    plan, info = prepare()
    if p.parse_args().save:
        if info["new_actor_wires"] > CAP:
            raise ValueError("This allocation exceeds the previously set diagnostic cap")
        path = ROOT / HERE.name / "private/ROLE_FACTORIAL.json"
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            with path.open("x") as file:
                json.dump(plan, file, ensure_ascii=False, indent=2)
        except FileExistsError:
            if read(path) != plan:
                raise ValueError("Role factorial registration changed") from None
    print(json.dumps(info, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
