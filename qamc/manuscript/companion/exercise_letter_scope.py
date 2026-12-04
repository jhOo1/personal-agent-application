"""Exercise the correspondence writer's guidance boundary without any API calls."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
REPORT = ROOT / "qamc/implementation/reports/qamc_contextual_match_v2_20261112"
sys.path.insert(0, str(REPORT / "b2_diet_query_specialist_replay_v1"))
from serve_correspondence import generate

TASK = {"query": "Draft a letter to the club.", "current_context": "", "facts": []}
SOURCES = [
    {"memory_id": "M0", "text": "My usual salutation is Hello."},
    {"memory_id": "M1", "text": "My private hobby is collecting violet marbles."},
]


def collect(note):
    requests = []

    def respond(stage, wire):
        requests.append((stage, wire))
        if stage == "Selector":
            answer = json.dumps({
                "preference_actions": [{"memory_id": "M0", "decision": "APPLY"}, {"memory_id": "M1", "decision": "DROP"}],
                "unresolved_ids": [], "use_bounds": {"M0": note},
            })
            return {"status": "OK", "answer": answer}
        return {"status": "OK", "answer": "Synthetic delivery"}

    result = generate(TASK, SOURCES, respond)
    assert result["status"] == "OK" and [s for s, _ in requests] == ["Selector", "Actor"]
    return [wire["messages"] for _, wire in requests]


if __name__ == "__main__":
    dropped = SOURCES[1]["text"]
    clean_selector, clean_writer = collect("Use the preferred salutation.")
    echo_selector, echo_writer = collect("Use the preferred salutation. " + dropped)
    assert clean_selector == echo_selector and dropped in json.dumps(clean_selector)
    assert clean_writer[0] == echo_writer[0]
    assert SOURCES[0]["text"] in clean_writer[0]["content"]
    assert dropped not in json.dumps(clean_writer) and dropped not in echo_writer[0]["content"]
    body = json.loads(echo_writer[1]["content"])
    assert dropped in body["selected_memory_use_guidance"][0]["use_instruction"]
    print("Both requests retain one source. Only the echoed guidance exposes the second source to the writer.")
