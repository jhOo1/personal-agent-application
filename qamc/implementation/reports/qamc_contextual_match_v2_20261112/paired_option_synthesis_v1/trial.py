"""One shared pair of frozen drafts per exposed task; two one-call synthesis arms."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
from runpy import run_path

HERE = Path(__file__).resolve().parent
PROMPTS = {
    "FREE": "Use the two draft answers as working material. Write the best complete answer to the user's task. You may use, combine, or discard ideas from either draft, or supply better ones. Check the answer for accuracy, feasibility, preference fit, and completeness. Return only the finished answer.",
    "OPTION": "Use the two draft answers as working material. For each option you actually recommend, choose a concrete activity or item that gives the intended person a useful choice. Trace how that very option would be used, including timing, prerequisites, or fallback if needed. Carry its applicable restrictions through those steps. If combining details would make the option unusable, change the steps or choose a different option. Keep flexible preferences optional. Preserve the rest of the requested deliverable. Return only the finished answer.",
}


def read(path):
    return json.loads(path.read_bytes())


def select(root):
    ids = set()
    for path in (root / "feasible_fallback_writer_v1/DetailedJudge/visible").glob("*/record.json"):
        unit = read(path)["unit"]
        if unit["method"] == "GENERAL":
            prompt = read(path.with_name("request.json"))["messages"][-1]["content"]
            roles, = re.findall(r"^【intent】：([ABC]+)\s*$", prompt, re.M)
            if "B" in roles:
                ids.add(unit["root_id"])
    assert len(ids) == 26
    return ids


def prepare(root, original):
    ids = select(root)
    pairs = {uid: [] for uid in ids}
    for study, arm in (("feasible_fallback_writer_v1", "GENERAL"), ("self_contained_option_writer_v1", "CONSTRUCT")):
        for path in (root / study / "Writer/visible").glob("*/record.json"):
            unit = read(path)["unit"]
            uid = unit["root_id"]
            if uid in ids and unit["method"] == arm:
                assert read(path.with_name("request.json"))["messages"][1:] == original[uid]["GENERAL"]["messages"][1:]
                pairs[uid].append(read(path.with_name("response.json"))["answer"])
    jobs = {}
    for i, uid in enumerate(sorted(ids, key=lambda u: hashlib.sha256(u.encode()).digest())):
        assert len(pairs[uid]) == 2 and all(pairs[uid])
        drafts = pairs[uid][::1 if i % 2 == 0 else -1]
        jobs[uid] = {}
        for arm, instruction in PROMPTS.items():
            wire = deepcopy(original[uid]["GENERAL"])
            prefix, separator, suffix = wire["messages"][0]["content"].rpartition("\n\n")
            assert separator and suffix.startswith("Compose the best complete answer")
            wire["messages"][0]["content"] = prefix + separator + instruction
            packet = json.loads(wire["messages"][1]["content"])
            packet["draft_answers"] = drafts
            wire["messages"][1]["content"] = json.dumps(packet, ensure_ascii=False)
            jobs[uid][arm] = wire
        assert jobs[uid]["FREE"]["messages"][1:] == jobs[uid]["OPTION"]["messages"][1:]
    return jobs


if __name__ == "__main__":
    backend = run_path(str(HERE.parent / "feasible_fallback_writer_v1/trial.py"))
    backend["run"](HERE.name, prepare(backend["ROOT"], backend["prepare"]()))
