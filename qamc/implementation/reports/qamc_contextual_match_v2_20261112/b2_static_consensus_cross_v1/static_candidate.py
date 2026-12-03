"""Hold the capability choice fixed and run the registered candidate downstream."""
import json
from pathlib import Path
import sys

PARENT = Path(__file__).resolve().parent.parent / "b2_packet_state_policy_v1"
sys.path.insert(0, str(PARENT))
from generate import generate
from runtime_core import LANES


def static_candidate(task, sources, request):
    def fixed_capabilities(stage, wire):
        if stage == "ExtensionRoute":
            return {"status": "OK", "answer": json.dumps({"active": list(LANES)})}
        return request(stage, wire)

    result = generate(task, sources, fixed_capabilities)
    result["statuses"].pop("ExtensionRoute")
    return result
