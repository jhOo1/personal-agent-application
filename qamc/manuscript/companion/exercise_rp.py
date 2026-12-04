"""Exercise the portable RP comparator offline, optionally replaying the exposed 16-task ledger."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "qamc/implementation/reports/qamc_contextual_match_v2_20261112/b2_packet_state_policy_v1"))
from rp_generator import generate


def smoke():
    stages = []

    def respond(stage, wire):
        stages.append(stage)
        assert wire["model"] == "qwen3.8-flash"
        if stage == "Actor":
            packet = json.loads(wire["messages"][1]["content"])
            assert packet["preference_use_policy"] == [{"memory_id": "M0", "policy": "C"}]
            return "synthetic answer"
        return '{"rankings":[{"memory_id":"M0","order":"CBA"}]}'

    result = generate(dict(query="Suggest an outing.", current_context="", facts=[]),
                      [dict(memory_id="M0", text="I require step-free access.")], "", respond)
    assert stages == ["RPR_MLE", "RPR_IPE", "Actor"] and result == "synthetic answer"


def replay(folder):
    class Unavailable(Exception):
        pass

    cards = json.loads((folder / "PUBLIC_TASKS.json").read_bytes())
    assert len(cards) == 16 and all("/reserve_dev_v1/" in uid for uid in cards)
    counts = Counter()
    for row in json.loads((folder / "RESULT_ROWS.json").read_bytes()):
        if row["method"] != "RPR_PAPER_FULL":
            continue
        card = cards[row["uid"]]
        task = dict(query=card["query"], current_context=card["current_context"], facts=card["fixed_facts"])
        sources = [{k: m[k] for k in ("memory_id", "text")} for m in card["memories"]]

        def saved(stage, wire):
            equal = wire == row["requests"][stage]
            counts[stage, equal] += 1
            if not equal:
                assert stage == "Actor"
                expected = row["requests"][stage]
                current_body = json.loads(wire["messages"][-1]["content"])
                archived_body = json.loads(expected["messages"][-1]["content"])
                assert current_body.pop("preference_use_policy") != archived_body.pop("preference_use_policy")
                assert current_body == archived_body and wire["messages"][:-1] == expected["messages"][:-1]
                assert dict(wire, messages=expected["messages"]) == expected
            if not equal or row["statuses"][stage] != "OK":
                raise Unavailable
            return row["generation"][stage]

        try:
            generate(task, sources, "", saved)
        except Unavailable:
            continue
    assert counts == {("RPR_MLE", True): 16, ("RPR_IPE", True): 15,
                      ("Actor", True): 13, ("Actor", False): 1}
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--development-ledger", type=Path)
    args = parser.parse_args()
    smoke()
    print("Three-call synthetic RP comparison passed")
    if args.development_ledger:
        print(replay(args.development_ledger))
