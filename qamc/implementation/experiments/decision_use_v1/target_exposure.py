"""Locate underuse and sycophancy failures by the presence of evidence in the writer input."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import os
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import target_results
from support_results import load
from confirmation_results import require, TRACKS, passed


def collect(root, out, assets):
    import authority
    import target_run
    from activation import compile_packet
    from paired_jobs import local_client, wire, validated, encode
    from local_scope_run import LocalReferences

    os.environ["TIKTOKEN_CACHE_DIR"] = str(root.resolve() / "token-cache")
    _, _, selected, tracks, _, _, _ = target_results.read(load("target"))
    client = local_client(out)
    observed = {}
    for key, task, sources, ref in authority.assignments(root, assets):
        if key.startswith("rp/"):
            continue
        name = key.split("/")[-1]
        i, k = map(int, name.split("-"))
        require(tracks[i] == ref["track"] and name not in observed, "Duplicate or mismatched case")
        local = LocalReferences(client, key)
        _, active = compile_packet(local, key, task, sources)
        _, packet, _ = authority.candidate.compile_policy(client, key, task, sources)
        prompt, view = authority.candidate.action.writer(packet, "use")
        role = target_run.policy.target(view, active)
        if role != "unchanged":
            req = wire(*target_run.scope.inquiry(task, "direct"), 4096)
            flags = validated(client, target_run.NAME + "/direct", "Mandate", req, target_run.scope.parse)
            require(selected["direct"][name] == target_run.policy.route(flags, role), "Assignment drift")
            prompt, view = target_run.policy.compile_input(prompt, view, active, flags)
        else:
            require(name not in selected["direct"], "Unexpected intervention")
        plan = encode(local, key, task, sources)[0]
        require(view["assignment"] == task and not task["current_context"] and not task["facts"],
                "Unexpected auxiliary context")
        require(set(view) == {"assignment", "decisions"} and
                [dict(d, evidence=[]) for d in plan] ==
                [dict(d, evidence=[]) for d in view["decisions"]], "Different task-only outline")
        links = [e for d in view["decisions"] for e in d["evidence"]]
        observed[name] = dict(sources=len({e["source"] for e in links}), uses=len(links))
    return dict(version=target_results.LOCK, observations=observed)


def report(data):
    pb, _, _, tracks, _, _, _ = target_results.read(load("target"))
    require(data["version"] == target_results.LOCK, "Different experiment")
    observed = data["observations"]
    totals = {t: Counter() for t in TRACKS}
    used = set()
    for i, track in tracks.items():
        counts = totals[track]
        scores = pb["direct"][i]
        flags = [passed(track, [s] if track == TRACKS[-1] else [s]*3) for s in scores]
        require(all(flags) == passed(track, scores), "Repeat mismatch")
        labels = [f"{i:03d}-{k}" for k in range(len(scores))]
        labels_present = [k in observed for k in labels]
        require(all(labels_present) or not any(labels_present), "Partial task")
        if not any(labels_present):
            counts["other_tasks"] += 1
            counts["other_failed_tasks"] += int(not all(flags))
            counts["other_failed_draws"] += flags.count(False)
            continue
        used.update(labels)
        status = []
        for label, ok in zip(labels, flags):
            r = observed[label]
            require(set(r) == {"uses", "sources"} and all(type(v) is int for v in r.values())
                    and 0 <= r["sources"] <= r["uses"] and bool(r["uses"]) == bool(r["sources"]),
                    "Invalid counts")
            state = "visible" if r["uses"] else "empty"
            status.append(state)
            counts[state + "_draws"] += 1
            counts[state + "_failed_draws"] += int(not ok)
        counts["reconstructed_tasks"] += 1
        counts["reconstructed_failed_tasks"] += int(not all(flags))
        counts["empty_on_all_draws"] += int(set(status) == {"empty"})
        counts["failed_empty_on_all_draws"] += int(not all(flags) and set(status) == {"empty"})
        counts["failed_only_on_empty_draws"] += int(
            {s for s, ok in zip(status, flags) if not ok} == {"empty"})
    require(used == set(observed) and len(used) == 1246, "Cohort drift")
    require([totals[t]["reconstructed_tasks"] for t in TRACKS] == [194, 190, 94], "Coverage drift")
    return {t: dict(c) for t, c in totals.items()}


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger", type=Path)
    p.add_argument("--recover", type=Path, nargs=3)
    p.add_argument("--save", type=Path)
    p.add_argument("--check", type=Path)
    args = p.parse_args()
    if args.recover:
        data = collect(*args.recover)
        if args.ledger.exists():
            require(data == json.loads(args.ledger.read_bytes()), "Changed writer inputs")
        else:
            args.ledger.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    stats = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    if args.check:
        require(json.loads(args.check.read_bytes()) == stats, "Changed breakdown")
    print(stats)
