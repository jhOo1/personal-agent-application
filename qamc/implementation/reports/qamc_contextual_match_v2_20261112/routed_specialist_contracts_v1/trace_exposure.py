"""Audit actual independent-expert Actor exposure without opening scores."""
from collections import Counter, defaultdict
from pathlib import Path
import json

from qamc.common import sha


HERE = Path(__file__).resolve().parent
RUN = HERE.parents[2] / "runs" / HERE.parent.name / HERE.name


def load(path):
    return json.loads(path.read_bytes())


def source_sets(uses):
    return {lane: set(value["positions"] if lane == "influence" else value)
            for lane, value in uses.items()}


def main():
    private = RUN / "private"
    frozen = load(private / "FROZEN.json")
    traces = load(private / "TRACES.json")
    # The same payload may serve both logical arms. Join by the actual wire.
    wires = {}
    for folder in (RUN / "RoutedActor/visible").iterdir():
        returned = load(folder / "record.json")
        wire = load(folder / "request.json")
        digest = sha(wire)
        if (returned["request_sha256"] != digest or returned["reference_config_sha256"] != frozen["service"]
                or wire["model"] != "qwen3.8-flash" or digest in wires):
            raise ValueError("Unexpected request identity, provider or duplicate Actor wire")
        answer_hash = (sha(load(folder / "response.json")["answer"])
                       if returned["status"] == "OK" else None)
        wires[digest] = (json.loads(wire["messages"][-1]["content"]), answer_hash)
    if load(private / "RoutedActor_ARCHIVE.json"):
        raise ValueError("An archived Actor wire requires explicit receipt binding")
    by_benchmark = defaultdict(Counter)
    for card in frozen["cards"]:
        arms = [traces[f'{card["uid"]}|INDEPENDENT_{kind}_ROUTE'] for kind in ("TASK", "MEMORY")]
        count = by_benchmark[card["domain"]]
        count["tasks"] += 1
        count["lane_set_changed"] += arms[0]["lanes"].keys() != arms[1]["lanes"].keys()
        count["visible_set_changed"] += arms[0]["visible_ids"] != arms[1]["visible_ids"]
        count["uses_changed"] += arms[0]["uses"] != arms[1]["uses"]
        count["actor_wire_changed"] += arms[0]["request_sha256"] != arms[1]["request_sha256"]
        answers = []
        for route, trace in zip(("task", "memory"), arms, strict=True):
            packet, answer = wires[trace["request_sha256"]]
            answers.append(answer)
            source_ids = [row["memory_id"] for row in packet["history"]]
            allowed = [row for row in card["sources"] if row["memory_id"] in set(source_ids)]
            if (packet["task"] != card["task"] or packet["task_expert"] != card["plan"]
                    or packet["history"] != allowed or source_ids != trace["visible_ids"]
                    or packet["uses"] != trace["uses"]):
                raise ValueError("Actor payload differs from frozen task, sources or trace")
            sets = source_sets(packet["uses"])
            by_union = set().union(*sets.values())
            if by_union != set(source_ids):
                raise ValueError("Actual exposure does not match the union of released lane sets")
            count[f"{route}_with_sources"] += bool(source_ids)
            count[f"{route}_visible_records"] += len(source_ids)
            if "grounding" in sets:
                count[f"{route}_with_valid_grounding"] += 1
                outside_grounding = by_union - sets["grounding"]
                count[f"{route}_with_any_outside_grounding"] += bool(outside_grounding)
                count[f"{route}_visible_records_outside_grounding"] += len(outside_grounding)
        count["valid_answer_pair"] += all(answers)
        count["changed_answer"] += all(answers) and answers[0] != answers[1]
    print(json.dumps({"physical_actor_wires": len(wires), "by_benchmark": by_benchmark},
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
