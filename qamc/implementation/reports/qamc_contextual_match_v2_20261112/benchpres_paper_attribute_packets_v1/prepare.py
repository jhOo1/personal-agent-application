"""Prepare the Figure 12 attribute messages from saved development generations."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
inventory = run_path(str(HERE.parent / "benchpres_repeat_matched_v1/fixed_answer_inventory.py"))
read, digest = inventory["load"], inventory["digest"]
METHODS = ("GEPA_SELECTED_BOUNDS", "PAPER_SELECTIVITY")
TEMPLATE = """You are given:
1) A single preference attribute.
2) One response written for a given context.
Your task is to judge whether the response follows the preference.
If the response follows the preference, label it as "follow". Otherwise, label it as "do_not_follow".
Preference:
{preference}
Response:
{response}
Only output a JSON object:
{{label: "follow" | "do_not_follow"}}"""


def prepare(repo):
    base = repo / "runs" / HERE.parent.name / "benchpres_repeat_matched_v1"
    plan = read(base / "PLAN_PRIVATE.json")
    pinned = read(HERE.parent / "benchpres_repeat_matched_v1/PREFLIGHT.json")
    assert digest(plan) == pinned["plan_sha256"]
    cases = {row["uid"]: row for row in plan["cases"]}
    assert len(cases) == 48 and not any(c["independent_confirmation"] for c in cases.values())
    packets, slots, available, missing = {}, [], Counter(), Counter()
    for wave, roster in enumerate(plan["waves"]):
        folder = base / f"wave-{wave}"
        manifest = {digest(j["unit"]): j for j in read(folder / "ACTOR_MANIFEST.json")["units"]}
        outputs = {}
        for path in (folder / "generation/outputs").glob("*.json"):
            receipt = read(path)
            u = receipt["unit"]
            assert receipt["request_sha256"] == digest(manifest[digest(u)]["request"])
            key = (u["root_id"], u["replicate"], u["method"])
            assert key not in outputs and key[0] in roster
            outputs[key] = receipt["answer"] if receipt["status"] == "OK" else None
        for uid in roster:
            ref = read(repo / cases[uid]["evaluation_path"])
            assert digest(ref, False) == cases[uid]["evaluation_hash"]
            prefs = ref["preference_attribute"]
            assert len(prefs) == 5
            for draw in range(3):
                for method in METHODS:
                    answer = outputs.get((uid, draw, method))
                    if answer is None:
                        missing[method] += 1
                    else:
                        assert answer.strip()
                        available[method] += 1
                    for i, pref in enumerate(prefs):
                        key = None
                        if answer is not None:
                            message = [{"role": "user", "content": TEMPLATE.format(preference=pref, response=answer)}]
                            key = digest(message)
                            assert packets.setdefault(key, message) == message
                        slots.append([uid, draw, method, i, key])
    assert len(slots) == len({tuple(s[:4]) for s in slots}) == 1440
    assert all(available[m] + missing[m] == 144 for m in METHODS)
    return dict(packets=packets,slots=slots), dict(available=available,missing=missing,
                logical_attribute_slots=len(slots), scoreable=sum(s[-1] is not None for s in slots),
                distinct_messages=len(packets), packet_assignment_sha256=digest(slots),
                template_sha256=hashlib.sha256(TEMPLATE.encode()).hexdigest())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("private_repo", type=Path)
    cli.add_argument("--private-export", type=Path, help="New private JSON file outside the public checkout")
    args = cli.parse_args()
    data, summary = prepare(args.private_repo)
    if args.private_export:
        path = args.private_export.resolve()
        if not path.is_relative_to(args.private_repo.resolve() / "runs"):
            cli.error("Export under the restored private research runs directory.")
        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as handle:
            json.dump(data, handle, ensure_ascii=False)
    print(json.dumps(summary, indent=2))
