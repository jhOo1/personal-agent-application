"""Audit exact full RealPref target sessions on delivered QAMC writer requests."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path

from qamc.common import sha


def score_outputs(root, load):
    judged = defaultdict(dict)
    for folder in (root / "transport").glob("RealPrefAuthorScoring-*/visible/*"):
        record = load(folder / "record.json")
        uid, label = (record["unit"][key] for key in ("root_id", "method"))
        if label.startswith("QAMC/"):
            judged[uid][label.split("/")[1]] = {"status": record["status"],
                "answer": load(folder / "response.json")["answer"] if record["status"] == "OK" else None}
    return judged


def terminal_inputs(root, load):
    inputs = {}
    for folder in sorted((root / "transport").glob("RealPrefGeneration*/visible/*")):
        record = load(folder / "record.json")
        if record["unit"]["method"] == "QAMC":
            request = load(folder / "request.json")
            if sha(request) != record["request_sha256"]:
                raise ValueError("Generation request does not match archived receipt")
            inputs[record["unit"]["root_id"]] = request
    return inputs


def audit(root, author, study):
    a, blob, expand = (study[key] for key in ("a", "blob", "expand"))
    index = blob(author, "test_data/context_history_index.json")[study["CONFIG"]]
    random = blob(author, "test_data/random_conversation.json")
    enrolled = a.read(root / "ALLOCATED_INPUTS.json")
    assigned = a.read(root / "PRIVATE_ASSIGNMENTS.json")
    judged = score_outputs(root, a.read)
    requests = terminal_inputs(root, a.read)
    _, score = study["scorer"](author)
    summary = defaultdict(Counter)
    for uid, grades in judged.items():
        item = enrolled[uid]
        persona, target = assigned[uid]
        prefix = f"test_data/user/{persona}/data_{persona}"
        sessions = expand(index[persona], target, blob(author, f"{prefix}_pref_conversation.json"),
                          blob(author, f"{prefix}_event_conversation.json"), random)
        target_ids = set()
        for source, (is_target, turns) in zip(item["sources"], sessions, strict=True):
            if source["text"] != "\n\n".join(f"{t['role']}: {t['content']}" for t in turns):
                raise ValueError("Candidate record differs from the frozen author projection")
            if is_target:
                target_ids.add(source["memory_id"])
        try:
            packet = json.loads(requests[uid]["messages"][-1]["content"])
        except (KeyError, ValueError):
            packet = None
        bucket = "other_writer_contract"
        if isinstance(packet, dict) and isinstance(packet.get("history"), list):
            exact = {s["memory_id"] for s in item["sources"] if s in packet["history"]}
            count = len(exact & target_ids)
            bucket = "all" if count == len(target_ids) else "none" if not count else "some"
        accepted = score(grades.get("compliance", {"status": "MISSING"}))
        summary[bucket]["delivered"] += 1
        if accepted is not None:
            summary[bucket]["valid_compliance"] += 1
            summary[bucket]["compliance_score_sum"] += accepted
            summary[bucket]["compliance_ge_4"] += int(accepted >= 4)
    return {"assigned": len(enrolled), "with_scored_writer": len(judged),
            "exact_full_target_sessions_on_compiled_paths": dict(summary)}


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("run", type=Path)
    p.add_argument("author", type=Path)
    args = p.parse_args()
    if not (args.run / "SETTLED.json").exists():
        p.error("Wait for the primary run to settle")
    trial = run_path(str(Path(__file__).with_name("trial.py")))
    print(json.dumps(audit(args.run, args.author, trial), indent=2, sort_keys=True))
