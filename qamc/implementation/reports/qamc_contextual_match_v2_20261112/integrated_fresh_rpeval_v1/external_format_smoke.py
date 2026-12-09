"""Exercise the frozen entry on an invented CUPID-format English fixture."""

import json
from pathlib import Path
from runpy import run_path
import sys


def english_fixture(formatter):
    # The sentinel values stand in for fields restricted to the evaluator.
    interactions = [
        {
            "contextual_preference": f"PRIOR_EVALUATOR_METADATA_{i}",
            "dialogue": [
                {"role": "user", "content": "I need to avoid peanuts." if i == 1 else f"User turn {i}."},
                {"role": "assistant", "content": f"Assistant turn {i}."},
            ],
        } for i in range(8)
    ]
    fixture = {
        "current_request": "Recommend three options for a light lunch near my office.",
        "current_contextual_preference": "CURRENT_EVALUATOR_METADATA",
        "current_checklist": ["CHECKLIST_EVALUATOR_METADATA"],
        "prior_interactions": interactions,
    }
    sources = [
        {
            "memory_id": f"M{i}",
            "text": formatter([{"dialogue": row["dialogue"]}])
            .removeprefix("### Session 1\n\n").removesuffix("\n\n---"),
        }
        for i, row in enumerate(fixture["prior_interactions"])
    ]
    joined = "\n\n---\n\n".join(
        f"### Session {i}\n\n{row['text']}" for i, row in enumerate(sources, 1)
    ) + "\n\n---"
    assert joined == formatter(fixture["prior_interactions"])
    task = {"query": fixture["current_request"], "facts": [], "current_context": ""}
    return task, sources


def smoke(cupid_checkout):
    formatter = run_path(str(cupid_checkout / "utils" / "formatting.py"))["format_interaction_log"]
    reports = Path(__file__).resolve().parent.parent
    sys.path.insert(0, str(reports / "integrated_candidate_v1"))
    from entry_render import generate
    from exclusion_policy import explicit_limit
    from integrated_routing import route
    from serve_specialist import uses_specialist

    task, sources = english_fixture(formatter)
    assert route(task) == "advice" and not uses_specialist(task)
    assert not explicit_limit(sources[1]["text"])

    ranks = {"rankings": [{"memory_id": f"M{i}", "order": "CAB" if i < 3 else "ABC"}
                          for i in range(8)]}
    replies = {
        "ExtensionRoute": {"active": ["influence"]},
        "PacketPreparation": {"influence": ranks},
        "IPE": ranks,
        "ExtensionPlan": {"deliverable": "Lunch choices", "requirements": [],
                          "open_decisions": [], "delivery_checks": []},
    }
    stages = []

    def dispatch(stage, wire):
        stages.append(stage)
        assert wire["model"] == "qwen3.8-flash"
        assert "EVALUATOR_METADATA" not in json.dumps(wire, ensure_ascii=False)
        if stage == "Writer":
            packet = json.loads(wire["messages"][-1]["content"])
            assert packet["history"] == sources[:3]
            return {"status": "OK", "answer": "Fixture response."}
        return {"status": "OK", "answer": json.dumps(replies[stage])}

    result = generate(task, sources, dispatch)
    assert result["status"] == "OK"
    assert stages == ["ExtensionRoute", "PacketPreparation", "IPE", "ExtensionPlan", "Writer"]
    print("Author format reproduced byte-for-byte. Five simulated requests excluded evaluator fields.")
    print("The English fixture used general advice and retained the selected packet.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: external_format_smoke.py /path/to/CUPID-checkout")
    smoke(Path(sys.argv[1]).resolve())
