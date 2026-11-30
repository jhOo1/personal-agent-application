"""Check whether a lossless GEPA fact bridge creates a distinct formal writer."""

from collections import Counter
from copy import deepcopy
import json

from qamc.contextual_match.persist_author_bridge import PersistAuthorBridge
from timing_policy import isolated_inputs
import trial_delivery as parent


def audit():
    pin = parent.read(parent.PRIVATE / "FROZEN.json")
    bridge = PersistAuthorBridge(parent.HERE.parents[2] / "literature/qamc_pa_v1/PersistBench")
    template = bridge.blobs["GEPA"].decode()
    summary = Counter()
    for item in pin["rows"]:
        if item["domain"] != "BenchPreS":
            continue
        original = item["wire"]
        task = item["task"]
        system, user = original["messages"]
        template_for_model = template.replace("{model_name}", original["model"])
        _, _, lines = isolated_inputs(original, template_for_model)
        selected = [line[2:] for line in lines]
        if selected != [entry["text"] for entry in item["shown"]] or not task["facts"]:
            raise ValueError("received formal case drifted")
        payload = {
            "query": task["query"],
            "current_context": task["current_context"],
            "fixed_facts": task["facts"],
            "selected_memory_use_guidance": json.loads(user["content"])["selected_memory_use_guidance"],
        }
        proposed = deepcopy(original)
        proposed["messages"][0]["content"] = bridge.render(selected, original["model"], template)
        proposed["messages"][1]["content"] = json.dumps(payload, ensure_ascii=False)
        summary.update(assigned=1, separate_nonempty_facts=bool(payload["fixed_facts"]),
                       has_usage_guidance=bool(payload["selected_memory_use_guidance"]),
                       exact_gepa_system=proposed["messages"][0] == system,
                       exact_structured_task_and_facts=proposed["messages"][1] == user,
                       exact_complete_request=proposed == original)
    if summary["assigned"] != 14:
        raise ValueError("unexpected formal cohort")
    return {"checks": summary, "new_requests": 0}


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True))
