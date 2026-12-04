"""Single-preference RP reconstruction with a constant public task id for tie draws."""
from functools import lru_cache
from pathlib import Path

from qamc.common import parse_object
from qamc.pa.core import Memory, PublicTask
from proposals.qamc_rpr_cross_benchmark.core import estimator_requests, generator_request


@lru_cache(maxsize=1)
def prompts():
    folder = Path(__file__).resolve().parents[3] / "proposals/qamc_rpreasoner_paper"
    return {name:(folder / (name+".md")).read_text() for name in ("mle","ipe","generator")}


def generate(task, sources, request):
    public = PublicTask("", task["query"], tuple(Memory(s["memory_id"],s["text"]) for s in sources),
                        task["current_context"], tuple(task["facts"]))
    estimates = {}
    replies = {stage: request("RPR_"+stage.upper(), wire)
               for stage, wire in estimator_requests(public, prompts()).items()}
    for stage, reply in replies.items():
        if reply["status"] != "OK":
            return reply
        try:
            estimates[stage] = parse_object(reply["answer"])
        except (KeyError,TypeError,ValueError):
            return {"status":"INVALID_ESTIMATE","answer":None}
    try:
        actor = generator_request(public,prompts(),estimates["mle"],estimates["ipe"])
    except (KeyError,TypeError,ValueError):
        return {"status":"INVALID_ESTIMATE","answer":None}
    return request("Actor",actor["request"])
