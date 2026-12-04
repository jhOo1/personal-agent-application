"""Optional single-service, single-scope batch execution for the scheduled generator."""
import json
from qamc.common import sha
from serve_scheduled import generate
from serve_specialist import core


def batch_generator():
    """Create a generator for one trusted batch. Discard it at the batch boundary."""
    plans = {}

    def execute(task, sources, request):
        def call(stage, wire):
            if stage != "ExtensionPlan":
                return request(stage, wire)
            if json.loads(wire["messages"][-1]["content"]) != {"task": task}:
                raise ValueError("Batch sharing requires the task-only plan format")
            key = sha(wire)
            if key in plans:
                return dict(plans[key])
            receipt = request(stage, wire)
            if receipt["status"] == "OK":
                try:
                    core.task_plan(receipt["answer"])
                except (AttributeError, KeyError, ValueError, TypeError):
                    return receipt
                plans[key] = dict(receipt)
            return receipt
        return generate(task, sources, call)
    return execute
