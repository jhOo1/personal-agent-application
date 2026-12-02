"""Run the project's three-call RP reconstruction using an injected first-draw client."""
from dataclasses import replace
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))
from proposals.qamc_rpreasoner_paper.fusion import aggregate
from runtime_core import parse_object, public, text_request


def generate(task, sources, tie_id, complete):
    """complete(stage, wire) returns raw answer text; tie_id only seeds original tied ranks."""
    prompt_dir = ROOT / "proposals/qamc_rpreasoner_paper"
    public_task = replace(public(task, sources), uid=tie_id)
    orders = {}
    for name in ("mle", "ipe"):
        wire = text_request((prompt_dir / (name + ".md")).read_text(), public_task.payload(), cap=8192)
        orders[name] = parse_object(complete("RPR_" + name.upper(), wire))
    rows = aggregate(public_task, **orders)
    packet = {**task, "source_evidence": sources,
              "preference_use_policy":[{"memory_id":r["memory_id"], "policy":r["policy"]} for r in rows]}
    wire = text_request((prompt_dir / "generator.md").read_text(), packet, cap=4096)
    return complete("Actor", wire)
