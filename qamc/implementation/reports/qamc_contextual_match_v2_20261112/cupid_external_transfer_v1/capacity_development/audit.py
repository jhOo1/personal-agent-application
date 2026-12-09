"""Measure recoverable duplicate text on the archived CUPID development inputs."""

from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import median
import sys

import tiktoken

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1] / "b2_packet_state_policy_v1")]
import assets
import runtime_core
from single_copy import single_copy_preparation

CAPACITY = 32768


def summarize(pairs):
    original, compact = zip(*pairs, strict=True)
    return {
        "cases": len(pairs),
        "original_tokens": {"median": median(original), "maximum": max(original)},
        "single_copy_tokens": {"median": median(compact), "maximum": max(compact)},
        "median_paired_reduction_percent": round(
            median(100 * (before - after) / before for before, after in pairs), 2),
        "above_capacity": {
            "original": sum(value > CAPACITY for value in original),
            "single_copy": sum(value > CAPACITY for value in compact),
        },
    }


def replay(research, author):
    _, _, formatter = assets.author_assets(author)
    encoder = tiktoken.get_encoding("cl100k_base")
    eligible_groups = assets.exposure_roster(research)
    seen = set()
    results = {}
    all_pairs = []

    def count(wire):
        return len(encoder.encode(assets.encode(wire["messages"]).decode()))

    archive = research / assets.HISTORICAL
    for name, directory in (("feedback", "cupid_feedback_v1"),
                            ("changing", "cupid_identifiability_v1")):
        pairs = []
        for row in assets.read(archive / directory / "INPUTS.json"):
            if name == "feedback":
                task = row["input"]["current_request"]
                sessions = row["input"]["prior_dialogues"]
                group = row["group"]
            else:
                task = row["query"]
                sessions = row["history"]
                group = assets.group(row["persona_id"])
            if group in seen or group not in eligible_groups:
                raise ValueError("Input is outside the distinct historical development roster")
            seen.add(group)
            sources = assets.serialize_sources([{"dialogue": session} for session in sessions], formatter)
            task = {"query": task, "current_context": "", "facts": []}
            state = runtime_core.initial_state(runtime_core.LANES)
            original = runtime_core.generalist_request(task, sources, state, 1, len(state))
            compact = single_copy_preparation(original)
            restore = json.loads(compact["messages"][-1]["content"])
            for memory in restore["task_and_evidence"]["memories"]:
                if "text" not in memory:
                    memory["text"] = memory["spans"][memory["memory_id"] + ":S0"]
            if restore != json.loads(original["messages"][-1]["content"]):
                raise ValueError("Single-copy preparation failed its lossless round trip")
            if compact["messages"][:-1] != original["messages"][:-1]:
                raise ValueError("Other preparation messages changed")
            pairs.append((count(original), count(compact)))
        results[name] = summarize(pairs)
        all_pairs.extend(pairs)
    return {"capacity_tokens": CAPACITY, "unique_development_groups": len(seen),
            "model_calls": 0, "cohorts": results, "all": summarize(all_pairs)}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("research_checkout", type=Path)
    parser.add_argument("cupid_author_checkout", type=Path)
    args = parser.parse_args()
    print(json.dumps(replay(args.research_checkout, args.cupid_author_checkout), indent=2, sort_keys=True))
