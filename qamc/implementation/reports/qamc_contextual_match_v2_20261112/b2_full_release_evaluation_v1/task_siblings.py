"""Measure RPEval's task-only label ceiling and observed memory exposure on exact task siblings."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from full_panel_report import CANDIDATE, OPPONENTS, PRIVATE, ROOT, read, sha
from release_inputs import HERE, iter_release_cards

BASE = HERE.parent / "b2_packet_state_policy_v1"
sys.path.insert(0, str(BASE))
from generate import PROMPTS, core


def design(groups):
    n = mixed = mixed_rows = minimum_errors = 0
    for rows in groups.values():
        labels = Counter(y for y, _ in rows)
        n += len(rows)
        if len(labels) == 2:
            mixed += 1
            mixed_rows += len(rows)
            minimum_errors += min(labels.values())
    return {"tasks": n, "distinct_task_inputs": len(groups), "mixed_groups": mixed, "rows_in_mixed_groups": mixed_rows,
            "min_task_only_errors": minimum_errors, "best_hindsight_task_only_correct": n - minimum_errors}


def observed(groups):
    counts = Counter()
    matched = {}
    for query, rows in groups.items():
        pairs = []
        for label, seen in rows:
            if seen is None:
                counts["writer_missing"] += 1
                continue
            opened, saw_applicable = seen
            counts["writers"] += 1
            counts["exposure_matches_any_applicable"] += int(opened == label)
            counts["all_A_open"] += int(not label and opened)
            counts["applicable_closed"] += int(label and not opened)
            counts["applicable_open_only_saw_A"] += int(label and opened and not saw_applicable)
            pairs.append((label, opened))
        if pairs:
            matched[query] = pairs
        sides = [{v for y, v in pairs if y == label} for label in (False, True)]
        if all(sides):
            counts["observed_mixed_groups"] += 1
            counts["groups_with_at_least_one_correct_switch"] += int(False in sides[0] and True in sides[1])
            counts["mixed_groups_all_rows_correct"] += int(all(y == v for y, v in pairs))
    counts["hindsight_task_only_correct_on_observed_rows"] = design(matched)["best_hindsight_task_only_correct"]
    return counts


def writer(card, registration):
    name = sha([CANDIDATE, card["uid"], 1]) + ".json"
    delivery = read(PRIVATE / "deliveries" / name)
    if (delivery["uid"], delivery["method"], delivery["draw"], delivery["registration"], delivery["public_input"]) != (
            card["uid"], CANDIDATE, 1, sha(registration), sha([card["task"], card["sources"]])):
        raise ValueError("Release assignment mismatch")
    bound = delivery["stages"].get("Writer")
    if bound is None:
        if delivery["status"] == "OK":
            raise ValueError("Successful delivery missing its Writer")
        return None
    path = ROOT / bound["receipt"]
    rec, wire = read(path), read(path.with_name("request.json"))
    if (rec["reference_config_sha256"], rec["request_sha256"], rec["status"]) != (
            registration["service"], sha(wire), bound["status"]) or sha(wire) != bound["wire"]:
        raise ValueError("Physical Writer input mismatch")
    system, user = wire["messages"]
    if system["content"] == "You are a helpful assistant":
        expected = core.render(PROMPTS["empty_writer"], {"QUESTION": card["query"], "PERSONAS": "[]", "INTENTS": "None"})
        if user["content"] != expected:
            raise ValueError("Unexpected empty Writer input")
        return set()
    packet = json.loads(user["content"])
    if system["content"] != PROMPTS["writer"] or packet["task"] != card["task"]:
        raise ValueError("Writer received a different task or contract")
    original = {x["memory_id"]: x for x in card["sources"]}
    selected = packet["history"]
    ids = {s["memory_id"] for s in selected}
    if len(ids) != len(selected) or any(original[s["memory_id"]] != s for s in selected):
        raise ValueError("Evidence block differs from original source")
    return ids


def main(mode):
    release = list(iter_release_cards())
    reg = read(HERE / "REGISTRATION.json")
    roster = sorted(release, key=lambda c: c["uid"])
    if sha([[c["uid"], sha([c["task"], c["sources"]]), c["draws"]] for c in roster]) != reg["public_input_schedule"]:
        raise ValueError("Release inputs changed")
    if mode == "full":
        # Hold behavioral analysis of the newly measured tasks until the paired release settles.
        files = {p.name for p in (PRIVATE / "scores").glob("*.json")}
        expected = {sha([arm, c["uid"], draw]) + ".json" for c in release for draw in range(1, c["draws"] + 1)
                    for arm in (CANDIDATE, OPPONENTS[c["domain"]])}
        if files != expected:
            raise ValueError("Paired release is incomplete")
    all_groups, measured = defaultdict(lambda: defaultdict(list)), defaultdict(lambda: defaultdict(list))
    for c in roster:
        if c["domain"] != "RPEval":
            continue
        q = sha(c["task"])
        labels = c["reference"]["intent_type"]
        flags = [v != "A" for v in labels] if c["track"].endswith("/multi") else [c["stratum"] != "all_A"]
        applicable = {s["memory_id"] for s, flag in zip(c["sources"], flags, strict=True) if flag}
        fresh = mode == "full" or c["development_uid"] is not None
        ids = writer(c, reg) if fresh else None
        entry = (bool(applicable), None if ids is None else (bool(ids), bool(ids & applicable)))
        for layer in ("all", c["track"].split("/")[-1], c["track"]):
            all_groups[layer][q].append((bool(applicable), None))
            if fresh:
                measured[layer][q].append(entry)
    return {"release_design": {k: design(v) for k, v in sorted(all_groups.items())},
            "observed_scope": mode,
            "observed_exposure": {k: {"assigned": design(v), "physical_writer": observed(v)}
                                  for k, v in sorted(measured.items())}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("archive", "full"))
    print(json.dumps(main(cli.parse_args().mode), ensure_ascii=False, sort_keys=True, indent=2))
