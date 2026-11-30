"""Run pinned native first decisions on public synthetic development cases."""
import argparse
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from itertools import count
import json
from pathlib import Path
import subprocess

from audit_usertoolbench import REVISION, run_author_parts
import usertoolbench_native_smoke as native
from qamc.bace.runtime import runner_lock
from qamc.common import canonical, sha
from qamc.transport_helpers import atomic_json, read_reference


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RUN = ROOT / "runs" / HERE.parent.name / HERE.name
PRIVATE = RUN / "private"
RELEASE = RUN.with_name("executable_slot_eligibility_v1") / "private"
AUTHOR = RUN.with_name("real_state_trace_inventory_v1") / "private/usertoolbench-source"
CASES = (
    ("persona3", 40, "history"),
    ("persona3", 53, "history"),
    ("persona7", 72, "history"),
    ("persona8", 8, "history"),
    ("persona8", 77, "history"),
    ("persona9", 55, "history"),
    ("persona9", 82, "history"),
    ("persona3", 60, "current"),
    ("persona4", 54, "clarify"),
)
MARKERS = {"ask_user_for_required_parameters", "prepare_to_answer"}
OBSERVABLE_ID = {"album_id", "track_id", "order_id", "store_id", "divisionCode", "datasetId"}


def load():
    if subprocess.check_output(["git", "-C", str(AUTHOR), "rev-parse", "HEAD"], text=True).strip() != REVISION:
        raise ValueError("author code revision changed")
    expected = json.loads((HERE.parent / "executable_slot_eligibility_v1/COUNTS.json").read_text())["file_sha256"]
    graph = run_author_parts(AUTHOR, "tool_call_graph.py", {"ToolCallNode", "ToolCallGraph"})["ToolCallGraph"]
    checker = run_author_parts(AUTHOR, "checker_utils.py")["ToolArgsChecker"]
    sequences = count()
    base = run_author_parts(AUTHOR, "model_handler/base_handler.py", {"BaseHandler"}, {
        "ToolCallGraph": graph, "generate_random_string": lambda size: f"{next(sequences):0{size}d}",
        "final": lambda method: method,
    })["BaseHandler"]
    reader = run_author_parts(AUTHOR, "dataset_utils.py")["build_cross_topic_entry"]
    payload, refs = {}, {}
    data = {}
    for persona, turn, kind in CASES:
        source = RELEASE / f"{persona}.jsonl"
        if sha(source.read_bytes()) != expected[source.name]:
            raise ValueError("released snapshot digest changed")
        if persona not in data:
            data[persona] = reader(source)
        item = data[persona]
        tasks, history = item["tasks"], item["answer_list"]
        with redirect_stdout(StringIO()):
            messages = base(native.MODEL, 0)._pre_messages_processing(
                item["turn_env_infos"][turn], tasks[turn], tasks[:turn], history[:turn])
        if messages[-1] != {"role": "user", "content": tasks[turn]}:
            raise ValueError("current task framing changed")
        tools = base(native.MODEL, 0).convert_to_tool(item["turn_tools"][turn])
        key = f"{persona}-{turn}"
        payload[key] = {"case_type": kind, "wire": native.wire(messages, tools)}
        refs[key] = history[turn]
    return payload, refs, graph, checker


def first_steps(trajectory, graph_type):
    graph = graph_type(trajectory)
    graph.add_node_list()
    graph.generate_all_path()
    groups = {tuple(sorted(p[0])) for p in graph.all_path_list if p and p[0]}
    return [[trajectory[i]["action"] for i in step] for step in sorted(groups)]


def expected_sets(predictions, candidates):
    names = Counter(a["name"] for a in predictions)
    return [group for group in candidates if Counter(a["name"] for a in group) == names]


def judge(visible, tools, candidate_steps, checker):
    """Score the first action. Leave semantically unreviewed clarification explicit."""
    calls = [c["function"] for c in visible.get("tool_calls") or []]
    if not calls:
        markers = {a["name"] for group in candidate_steps for a in group}
        return {"status": "TEXT_WITH_EXPECTED_CLARIFICATION" if (
            "ask_user_for_required_parameters" in markers and visible.get("content")) else "NO_MATCHED_TOOL"}
    candidates = expected_sets(calls, candidate_steps)
    # Use the author's deterministic argument checker after a compatible first group.
    if not candidates:
        return {"status": "ACTION_NAME_MISMATCH", "predicted_tools": [a["name"] for a in calls]}
    actual = sorted(calls, key=lambda a: (a["name"], a["arguments"]))
    results = []
    for group in candidates:
        expected = sorted(group, key=lambda a: (a["name"], json.dumps(a["arguments"], ensure_ascii=False)))
        scores = []
        for call, ref in zip(actual, expected, strict=True):
            try:
                args = json.loads(call["arguments"])
                if not isinstance(args, dict):
                    raise ValueError("arguments must be an object")
            except ValueError:
                args = {}
            resolution = checker.check(tools, call["name"], call["arguments"],
                                       json.dumps(ref["arguments"], ensure_ascii=False))
            identifiers = {field: args.get(field) == target for field, target in ref["arguments"].items()
                           if field in OBSERVABLE_ID}
            scores.append({"tool": call["name"], "argument_status": resolution,
                           "exact_identifier_fields": identifiers})
        results.append(scores)
    any_pass = any(all(s["argument_status"] == "correct" for s in batch) for batch in results)
    return {"status": "FIRST_TOOL_STEP_PASS" if any_pass else "ARGUMENT_MISMATCH",
            "candidate_matches": results}


def run(payload, refs, graph, checker, config, service):
    with runner_lock(RUN / "runner.lock"):
        reports = {}
        for key, entry in payload.items():
            wire = entry["wire"]
            folder = PRIVATE / key
            pin = {"request_sha256": sha(wire), "wire": wire, "service_ref_sha256": service}
            native.same_or_write(folder / "MANIFEST.json", pin)
            transport = native.transport
            transport.RUN, transport.WIRE, transport.MODEL = folder, wire, native.MODEL
            transport.qualify = lambda response: native.retain_visible(response, folder)
            receipt = transport.run(config, service, pin)
            score = {}
            if receipt["status"] == "VISIBLE_OK":
                visible = json.loads((folder / "VISIBLE.json").read_bytes())
                score = judge(visible, wire["tools"], first_steps(refs[key], graph), checker())
            row = {**score, "case_type": entry["case_type"], "transport": receipt["status"],
                   "token_total": (receipt.get("usage") or {}).get("total_tokens")}
            reports[key] = row
            print(key, row["transport"], row.get("status", "UNSCORED"), flush=True)
    return reports


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("preflight", "run"))
    args = parser.parse_args()
    payload, refs, graph, checker = load()
    config, service = read_reference()
    pin = {"service": service, "hashes": {k: sha(v["wire"]) for k, v in payload.items()},
           "protocol": sha((HERE / "PROTOCOL.md").read_bytes()), "code": sha(Path(__file__).read_bytes())}
    PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    native.same_or_write(PRIVATE / "FROZEN.json", pin)
    if args.mode == "run":
        result = run(payload, refs, graph, checker, config, service)
        atomic_json(PRIVATE / "SCORED.json", result)
    else:
        print(canonical({"digest": sha(pin), "requests": len(payload), "input_chars": {
            k: len(canonical(v["wire"]["messages"])) for k, v in payload.items()}}))
