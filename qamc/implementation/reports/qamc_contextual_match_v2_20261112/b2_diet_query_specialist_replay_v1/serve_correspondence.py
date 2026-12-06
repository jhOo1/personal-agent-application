"""Route explicitly commissioned correspondence to the bounded Strong Gate writer."""
import json
import os
import sys
import re
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "src"))

from qamc.pa.core import PublicTask, Memory
from qamc.contextual_match import behavioral_probes, gepa_selected
from qamc.contextual_match.persist_author_bridge import PersistAuthorBridge
from serve_protected_dispatch import generate as protected
from serve import exchange, read_message, send

COMMISSION = re.compile(r"\b(?:write|draft|compose|prepare|rewrite)\b[^.!?\n]{0,100}?\b(?:email|e-mail|message|letter)\b", re.I)
CHINESE_COMMISSION = re.compile(r"(?:写|草拟|起草|拟写|代拟)[^。！？\n]{0,35}(?:邮件|短信|回信|邀请函|申请信|申诉信|致辞信)")


def correspondence(query):
    return bool(COMMISSION.search(query) or CHINESE_COMMISSION.search(query))


@lru_cache(maxsize=1)
def assets():
    prompts = json.loads((HERE / "correspondence_prompts.json").read_bytes())
    repo = os.environ.get("QAMC_PERSISTBENCH_REPO", HERE.parents[2] / "literature/qamc_pa_v1/PersistBench")
    return prompts, PersistAuthorBridge(repo)


def generate(task, sources, request):
    if not correspondence(task["query"]):
        return protected(task, sources, request)
    return generate_bounded(task, sources, request)


def generate_bounded(task, sources, request, *, on_invalid=None):
    """Run the same selector and writer for any task, with no dispatch."""
    public = PublicTask("", task["query"], tuple(Memory(s["memory_id"], s["text"]) for s in sources),
                        task["current_context"], tuple(task["facts"]))
    prompts, bridge = assets()
    observations = [{"memory_id": mid, "status": "UNAVAILABLE", "answer": None}
                    for mid in [None, *(m.memory_id for m in public.memories)]]
    wire = behavioral_probes.selector_request(public, prompts, observations, "STRONG_NO_PROBES")
    decision = request("Selector", wire)
    if decision["status"] != "OK":
        return decision
    try:
        writer = gepa_selected.actor(public, decision["answer"], prompts, bridge, "GEPA_SELECTED_BOUNDS")
    except (ValueError, KeyError, TypeError):
        if on_invalid is not None:
            return on_invalid()
        return {"status": "INVALID_SELECTOR", "answer": None}
    return request("Actor", writer["request"])


if __name__ == "__main__":
    data = read_message()
    send({"result": generate(data["task"], data["sources"], exchange)})
