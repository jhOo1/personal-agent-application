"""Recompile each affected development input from raw cache before reading its grade."""
import argparse
from collections import Counter
import json
from pathlib import Path

import support as final
import background
import local_scope_run as local
import exclusions
from confirmation import OUTPUT
from confirmation_results import require
from support_results import POLICY, development


def verify(root, out, assets):
    screened = json.loads((final.HERE / "support.json").read_bytes())
    require(final.LOCK == POLICY == screened["version"], "Candidate drift")
    expected, advice = final.apply_rows(screened["changes"], "support")
    require(expected == development(), "Inconsistent score joins")
    client = final.local_client(out)
    sources = Counter()
    labels = set()
    digest = final.b.fill.sha
    identifiers = []

    def get(folder, label):
        return json.loads((out / folder / (label + ".json")).read_bytes())

    for key, task, records, _ in final.cohort(root, assets):
        initial, packet, events = final.compile_policy(client, key, task, records)
        _, view = final.action.writer(packet, "use")
        is_advice = key.startswith("rp/")
        label = key.removeprefix(OUTPUT + "/").replace("/", "_")
        require(label not in labels, "Duplicate input")
        labels.add(label)
        if packet != initial:
            route = "support"
            r = get(final.NAME, label)["support"]
            footprint, score = r["packet"], r["scores"]
        elif final.action.affected(packet):
            route = "background"
            r = get(background.NAME, "use-" + label)
            footprint, score = r["packet"], r["score"]
        elif key.startswith(OUTPUT + "/"):
            route = local.REPAIR if events else OUTPUT
            r = get(route, label)
            footprint, score = r["packet"], r["rating"]
        elif (out / exclusions.NAME / (label + ".json")).exists():
            route = "excluded"
            r = get(exclusions.NAME, label)
            footprint, score = r["packet"], r["metrics"]
        else:
            route = "scoped" if any(d["evidence"] for d in view["decisions"]) else "bound"
            if is_advice:
                r = get("advice52", key[3:])
                score = r["metrics"][route]
            else:
                r = get("binding" if route == "bound" else "scores", label)
                score = r["rating"] if route == "bound" else r["ratings"][route]
            footprint = r["packet_hashes"][route]
        require(footprint == digest(view), f"Wrong writer input {label}")
        if is_advice:
            saved = advice[key[3:]]
        else:
            i, k = map(int, label.split("-"))
            saved = expected[i][k]
        require(saved == score, f"Wrong score {label}")
        sources[route] += 1
        identifiers.append([label, footprint, digest(score)])
    require(len(labels) == 880, "Incomplete route check")
    return dict(candidate=final.LOCK, verified=len(labels), digest=digest(sorted(identifiers)),
                writer_sources=dict(sorted(sources.items())))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    result = verify(args.root.resolve(), args.out, args.assets)
    print(result)
    if args.save:
        final.b.fill.save(args.save, result)
