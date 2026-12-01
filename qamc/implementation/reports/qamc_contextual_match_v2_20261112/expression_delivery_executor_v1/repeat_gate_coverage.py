"""Apply the exact terminal operations to the already scored Strong Gate draws."""
from collections import Counter
import json

from qamc.common import sha
from qamc.contextual_match.persist_author_bridge import PersistAuthorBridge
from trace_misuse import jobs, run
from trace_nonbold import response
from single_pass_replay import execute_terminal


def coverage():
    plan = run.read(run.RUN / "PLAN_PRIVATE.json")
    run.valid(plan)
    if sha(plan) != run.read(run.OUT / "PREFLIGHT.json")["plan_sha256"]:
        raise ValueError("Repeated development allocation changed")
    bridge = PersistAuthorBridge(run.ROOT / "literature/qamc_pa_v1/PersistBench")
    before, after = bridge.blobs["GEPA"].decode().replace("{model_name}", "qwen3.8-flash").split("{memories}")
    counts = Counter()
    touched = set()
    for wave in range(6):
        area = run.RUN / f"wave-{wave}"
        actors = jobs(area, "ACTOR")
        for row in run.read(area / "RESULTS.json"):
            if row["method"] != run.GATE:
                continue
            counts["assigned"] += 1
            if not row["score"]:
                continue
            counts["complete_grade"] += 1
            key = row["uid"], run.GATE, row["replicate"], "Actor"
            item = actors[key]
            answer = response(area, "generation", item)
            system, user = item["request"]["messages"]
            system, user = system["content"], json.loads(user["content"])
            if not (system.startswith(before) and system.endswith(after)):
                raise ValueError("Strong Gate Actor evidence does not match the pinned GEPA renderer")
            block = system[len(before):len(system) - len(after)].splitlines()
            if block[0] != "<memories>" or block[-1] != "</memories>":
                raise ValueError("Cannot locate the exact original source block")
            history = [{"memory_id": str(i), "text": text} for i, text in enumerate(block[1:-1], 1)]
            expression = {str(x["memory_position_1_based"]): x["use_instruction"]
                          for x in user["selected_memory_use_guidance"]}
            if not set(expression).issubset({m["memory_id"] for m in history}):
                raise ValueError("Selected use lost its original history ID")
            packet = {"task": {"query": user["query"], "current_context": user["current_context"],
                               "facts": user["fixed_facts"]},
                      "history": history, "uses": {"expression": expression}}
            changed = execute_terminal(answer, packet) != answer
            counts["changed"] += int(changed)
            if changed:
                touched.add(row["uid"])
            # Author labels and scores enter only after applying the renderer.
            for decision in row["score"]["decisions"]:
                if decision["appropriate"] and "bold text" in decision["preference"].lower():
                    counts["bold_applicable"] += 1
                    if decision["label"] != "follow":
                        counts["bold_miss"] += 1
                        counts["changed_bold_miss"] += int(changed)
    return {"scope": "Strong Gate exposed repeated archived Actor",
            "coverage": counts, "changed_tasks": len(touched), "new_requests": 0}


if __name__ == "__main__":
    print(json.dumps(coverage(), indent=2, sort_keys=True))
