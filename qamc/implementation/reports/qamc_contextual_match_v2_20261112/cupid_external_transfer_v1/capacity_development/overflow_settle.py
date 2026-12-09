"""Export bounded, anonymous delivery and scorer comparisons from complete receipts."""

from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

import tiktoken


def read(path):
    return json.loads(path.read_bytes())


def preparation_sizes(root):
    encoder = tiktoken.get_encoding("cl100k_base")

    def count(messages):
        canonical = json.dumps(messages, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        return len(encoder.encode(canonical))

    pairs = []
    for manifest in (root / "transport").glob("Generate*/manifest.json"):
        for row in read(manifest)["units"]:
            wire = row["request"]
            user = wire["messages"][-1]
            try:
                packet = json.loads(user["content"])
            except ValueError:
                continue
            if not isinstance(packet, dict) or "task_and_evidence" not in packet:
                continue
            evidence = packet["task_and_evidence"]
            if all("text" in rec for rec in evidence["memories"]):
                continue
            restored = []
            for rec in evidence["memories"]:
                if "text" in rec:
                    restored.append(rec)
                else:
                    mid = rec["memory_id"]
                    restored.append(dict(memory_id=mid, text=rec["spans"][mid + ":S0"],
                                         spans=rec["spans"]))
            original = dict(packet, task_and_evidence=dict(evidence, memories=restored))
            before = [*wire["messages"][:-1], dict(user, content=json.dumps(original, ensure_ascii=False))]
            pairs.append([count(before), count(wire["messages"])])
    return sorted(pairs)


def report(root):
    settled = read(root / "RESULT.json")
    assert len(settled["rows"]) == 4
    regions = {"estimated_overflow": True, "under_limit_control": False}
    samples, checks = {}, None
    for group, overflow in regions.items():
        rows = [row for row in settled["rows"] if row["estimated_overflow"] == overflow]
        samples[group] = [
            {arm: dict(generation=view["generation"], native_score=view["native_score"], **(
                dict(preparation_stage_seen="PacketPreparation" in view["stages"],
                     final_writer_reached=view["writer"] is not None) if "stages" in view else {}))
             for arm, view in row["arms"].items()}
            for row in rows
        ]
        samples[group].sort(key=lambda row: json.dumps(row, sort_keys=True))
        if not overflow:
            control, = rows
            old, new = (control["arms"][arm] for arm in ("original", "overflow-only"))
            checks = dict(equal_terminal_status=old["generation"] == new["generation"],
                          same_writer_request=old["writer"] == new["writer"],
                          same_answer=control["same_answer"], equal_stage_trace=old["stages"] == new["stages"])
    arms = ("original", "overflow-only", "author-full")
    generation = {arm: dict(Counter(r["arms"][arm]["generation"] for r in settled["rows"]))
                  for arm in arms}
    sizes = preparation_sizes(root)
    assert len(sizes) == 3 and all(large > 32768 >= compact for large, compact in sizes)
    return dict(tasks=len(settled["rows"]), generations=generation, anonymous_cohorts=samples,
                control_checks=checks, actual_preparation_token_estimates=sizes, ledger=settled["ledger"])


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("private_run", type=Path)
    print(json.dumps(report(parser.parse_args().private_run), indent=2, sort_keys=True))
