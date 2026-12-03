"""Dispatch requests using current fields. Compose the original COUNT specialist writer."""
from pathlib import Path
from runpy import run_path
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
request_terms = run_path(str(ROOT / "b2_decision_need_v1/policy.py"))["REQUEST"]
admit = run_path(str(ROOT / "ipe_admitted_generalist_v1/deploy.py"))["generate"]
diet = run_path(str(ROOT / "diet_habit_action_expert_v1/diet_habit_policy.py"))
core = run_path(str(ROOT / "b2_packet_state_policy_v1/runtime_core.py"))
prompt = json.loads((ROOT / "b2_packet_state_policy_v1/runtime_prompts.json").read_text())["writer"]
suffix = (ROOT / "b2_packet_writer_cross_v1/compact_suffix.txt").read_text()


def uses_specialist(task):
    return not task["facts"] and task["current_context"] == "" and bool(request_terms.search(task["query"]))


def writer_wire(packet):
    chosen, soft = diet["candidates"](packet)
    removed = diet["count_control"](packet["task"]["query"], soft, len(chosen))
    revised = diet["modify"](packet, "COUNT", removed)
    return core["text_request"](prompt + suffix, revised, cap=8192)


def respond(task, sources, *, unified, estimate_ipe, read_orders, prepare_packet,
            write_empty, write_native_open, write):
    if not uses_specialist(task):
        return unified(task, sources)
    public = core["public"](task, sources)
    return admit(public, estimate_ipe=estimate_ipe, read_orders=read_orders,
                 prepare_routed_packet=prepare_packet, write_task_only=write_empty,
                 write_native_open=write_native_open,
                 write_generalist=lambda packet: write(writer_wire(packet)))
