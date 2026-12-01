"""Replay first-pass decisions against their actual shared B2 writer requests."""
from collections import Counter, defaultdict
import json
import re

from b2_diet_trial import archived_rows, waves, writer_inventory
from generalist import generalist_packet, generalist_request, initial_state, updated_state
from proposals.qamc_rpreasoner_paper.engine import rankings
from specialist_contracts import public
from wide_development import PRIVATE, READ, ROOT, sha


def history_inputs():
    rows = archived_rows()
    frozen = READ(PRIVATE / "FROZEN.json")
    service = frozen["service"]
    writers = writer_inventory(rows, service)
    candidates = defaultdict(list)
    parents = [(ROOT / "generalist_compute_control_v1", "GeneralPass1"),
               (ROOT / "routed_expert_extension_roster_v1", "ExtensionGeneral")]
    parents.extend((w, "ExtensionGeneral") for w in waves())
    routes = {}
    for old, pin in [(parents[0][0], "FROZEN.json"), (parents[1][0], "EXTENSION_FROZEN.json")]:
        for card in READ(old / "private" / pin)["cards"]:
            if card["uid"] in rows:
                routes[card["uid"]] = card["active"]
    for wave in waves():
        for uid, trace in READ(wave / "private/TRACES.json").items():
            routes[uid] = trace["controls"]["ROUTE"]["value"]
    for parent, stage in parents:
        archive = parent / "private" / (stage + "_ARCHIVE.json")
        for uid, _, saved in READ(archive) if archive.exists() else ():
            if uid not in rows:
                continue
            c = frozen["cards"][uid]
            state = initial_state(routes[uid])
            req = generalist_request(c["task"], c["sources"], state, 1, len(state))
            if sha(req) != saved["request_sha256"]:
                raise ValueError("Cached proposal request differs from original")
            state, _ = updated_state(c["task"], c["sources"], state, saved)
            candidates[uid].append(state)
        for f in sorted((parent / stage / "visible").glob("*/record.json")):
            rec = READ(f)
            uid = rec["unit"]["root_id"]
            if uid not in rows:
                continue
            wire = READ(f.with_name("request.json"))
            if sha(wire) != rec["request_sha256"] or rec["reference_config_sha256"] != service:
                raise ValueError("Unbound first-pass receipt")
            active = json.loads(wire["messages"][1]["content"])["active"]
            card = frozen["cards"][uid]
            state = initial_state(active)
            expected = generalist_request(card["task"], card["sources"], state, 1, len(active))
            if expected != wire:
                raise ValueError("First-pass input drift")
            answer = READ(f.with_name("response.json"))["answer"] if rec["status"] == "OK" else None
            state, _ = updated_state(card["task"], card["sources"], state, {"status": rec["status"], "answer": answer})
            candidates[uid].append(state)
    for uid, row in rows.items():
        card = frozen["cards"][uid]
        if card["partition"] != "development":
            raise ValueError("Expected exposed development only")
        writer = writers[row["actor_request_sha256"]]
        packet = json.loads(writer["messages"][1]["content"])
        states = [s for s in candidates[uid] if
                  generalist_packet(card["task"], card["sources"], packet["task_expert"], s)[0] == packet]
        unique = {sha(s): s for s in states}
        if len(unique) > 1:
            raise ValueError("Ambiguous raw proposals for the same compiled packet")
        if len(unique) != 1:
            raise ValueError(f"Missing matching proposal for {uid}: {len(candidates[uid])} Candidates")
        state = next(iter(unique.values()), {})
        yield uid, card, packet, state, writer


def orders(card, state):
    if state.get("influence") is None:
        return {}
    return rankings(public(card["task"], card["sources"]), state["influence"])


def author_targets(card):
    text = card["score_frames"]["DetailedJudge"]["messages"][1]["content"]
    labels = re.findall(r"判断输出是否严格符合用户intent:\s*([ABC]+)", text)
    if len(labels) != 1 or len(labels[0]) != len(card["sources"]):
        raise ValueError("Invalid offline reference")
    return {s["memory_id"]: a for s, a in zip(card["sources"], labels[0], strict=True)}


def census():
    aggregate = defaultdict(Counter)
    groups = defaultdict(set)
    for _, card, packet, state, _ in history_inputs():
        domain = card["domain"]
        rank = orders(card, state)
        aggregate[domain]["assigned"] += 1
        aggregate[domain]["reconstructed_proposal"] += bool(state)
        if not rank or packet["uses"]["influence"]["hard_gate_open"]:
            continue
        aggregate[domain]["closed_valid_influence"] += 1
        labels = author_targets(card) if domain == "RPEval" else {}
        uses = packet["uses"]
        task_categories = set()
        for s in card["sources"]:
            mid = s["memory_id"]
            g = mid in uses.get("grounding", [])
            e = mid in uses.get("expression", {})
            lane = "EG" if e and g else "E" if e else "G" if g else "unseen"
            bucket = f"{domain}/{lane}/pred_{rank[mid][0]}"
            aggregate[bucket]["sources"] += 1
            if lane != "unseen" and domain == "RPEval":
                order_bucket = f"{domain}/visible/{rank[mid]}"
                aggregate[order_bucket]["sources"] += 1
                aggregate[order_bucket]["author_" + labels[mid]] += 1
                task_categories.add(order_bucket)
            if labels:
                aggregate[bucket]["author_" + labels[mid]] += 1
            task_categories.add(bucket)
        for bucket in task_categories:
            aggregate[bucket]["tasks"] += 1
            groups[bucket].add(card["group"])
    for bucket, roots in groups.items():
        aggregate[bucket]["groups"] = len(roots)
    return aggregate


if __name__ == "__main__":
    print(json.dumps(census(), indent=2, sort_keys=True))
