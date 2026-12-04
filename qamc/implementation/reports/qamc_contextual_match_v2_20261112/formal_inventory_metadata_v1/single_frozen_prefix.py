"""Trace the frozen serving entry point through exact historical generation requests."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

from serve_correspondence import generate


def digest(wire):
    data = json.dumps(wire, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(data.encode()).hexdigest()


class Unavailable(Exception):
    pass


def analyze(folder):
    tasks = json.loads((folder / "PUBLIC_TASKS.json").read_bytes())
    rows = json.loads((folder / "RESULT_ROWS.json").read_bytes())
    if len(tasks) != 16 or any("/reserve_dev_v1/" not in uid for uid in tasks):
        raise ValueError("Unexpected development roster")
    archive = defaultdict(lambda: defaultdict(set))
    for row in rows:
        for stage, answer in row["generation"].items():
            if row["statuses"][stage] == "OK" and isinstance(answer, str):
                archive[row["uid"]][digest(row["requests"][stage])].add(answer)
    first, missing, complete, hits = Counter(), Counter(), Counter(), Counter()
    for uid, card in tasks.items():
        task = dict(query=card["query"], current_context=card["current_context"], facts=card["fixed_facts"])
        sources = [{k: m[k] for k in ("memory_id", "text")} for m in card["memories"]]
        stages = []

        def replay(stage, wire):
            if not stages:
                first[stage] += 1
            stages.append(stage)
            answers = archive[uid].get(digest(wire), set())
            if len(answers) != 1:
                missing[stage] += 1
                raise Unavailable
            hits[stage] += 1
            return dict(status="OK", answer=next(iter(answers)))

        try:
            result = generate(task, sources, replay)
        except Unavailable:
            continue
        complete[result["status"]] += 1
    return dict(tasks=len(tasks), first_stage=first, exact_payload_hits=hits,
                first_unavailable=missing, completed_status=complete)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("restored_development_folder", type=Path)
    print(json.dumps(analyze(parser.parse_args().restored_development_folder), sort_keys=True, indent=2))
