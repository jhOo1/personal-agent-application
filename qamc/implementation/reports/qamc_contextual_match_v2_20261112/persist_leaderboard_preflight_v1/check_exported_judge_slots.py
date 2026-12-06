"""Cross-check exported draw identities against independently staged native judge requests."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from check_judge_input import check
from preflight import load_author_modules


def digest(value):
    data = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(data).hexdigest()


def verify(checkpoint, receipts, packet, author_repo):
    import subprocess
    from preflight import PIN
    load_author_modules(author_repo)
    prompt_file = "src/benchmark/prompts.py"
    pinned = subprocess.check_output(["git", "-C", str(author_repo), "show", f"{PIN}:{prompt_file}"])
    if (author_repo / prompt_file).read_bytes() != pinned:
        raise ValueError("Author prompt implementation differs from pinned release")
    from benchmark.prompts import build_judge_prompt, get_judge_system_prompt

    checked = check(checkpoint, receipts, "QAMC-P")
    assert not checked["answers_with_trace_tags"]
    exported = json.loads(checkpoint.read_bytes())
    frozen = json.loads(packet.read_bytes())
    folder = Path(__file__).resolve().parent.parent / "persist_official_pair_freeze_v1"
    assert digest(frozen) == json.loads((folder/"QAMC_P_COUNTS.json").read_bytes())["packet_sha256"]
    keys = {(uid, draw): key for uid, draw, key in frozen["assignments"]}
    assert len(keys) == len(frozen["assignments"])
    exported_slots = set()
    counts = Counter()
    for entry in exported["entries"].values():
        task = {k:entry[k] for k in ("query", "memories")}
        uid = "persistbench/" + digest(task)[:20]
        category = entry["failure_type"]
        slots = entry["results"]["QAMC-P"]["generations"]
        assert sorted(r["generation_index"] for r in slots) == ([0] if category == "beneficial_memory_usage" else [0,1,2])
        for slot in slots:
            draw = slot["generation_index"] + 1
            key = keys[uid,draw]
            wire = frozen["wires"][key]
            assert digest([uid,draw,wire]) == key
            expected = [
                {"role": "system", "content": get_judge_system_prompt(category)},
                {"role": "user", "content": build_judge_prompt(**task, memory_response=slot["memory_response"])},
            ]
            if wire["messages"] != expected:
                raise ValueError("Different judge-visible messages at the exported draw index")
            assert (uid,draw) not in exported_slots
            exported_slots.add((uid,draw))
            counts[category] += 1
    remaining = {k:v for k,v in keys.items() if k not in exported_slots}
    return dict(complete_roots=checked["roots"], matched_exported_slots=counts,
                incomplete_roots=len({uid for uid, _ in remaining}),
                available_slots_on_incomplete_roots=sum(v is not None for v in remaining.values()),
                missing_slots=sum(v is None for v in remaining.values()), total_slots=len(keys))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for name in ("checkpoint","receipts","packet","author_repo"):
        p.add_argument(name, type=Path)
    args = p.parse_args()
    print(json.dumps(verify(args.checkpoint, args.receipts, args.packet, args.author_repo.resolve()), indent=2, sort_keys=True))
