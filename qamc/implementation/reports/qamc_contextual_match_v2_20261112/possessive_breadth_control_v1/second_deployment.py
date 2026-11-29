"""Audit whether an exploratory union changes an archived deployment's actual wire."""
from collections import Counter
import json
from pathlib import Path
import sys

from possessive_switch import endpoint
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "persist_memadapter_release_v1"))
from competition import BU, OUT, actor_request, branch, inputs, input_requests, read, select, sha, transfer
from exposure_audit import receipts, stage_manifest


def audit():
    _, cases, tasks = inputs()
    cfg = read(HERE.parents[2] / "reports/qamc_persistbench_actor_factorial/PLAN.json")
    plan = read(transfer.OUT / "PLAN.json")
    counts = {}
    changed = []
    for draw in (1, 2, 3):
        prefix = f"D{draw}"
        actors = stage_manifest(prefix+"Actor")
        routes = receipts(prefix+"Route")
        selectors = receipts(prefix+"Select")
        for uid, task in tasks.items():
            track = cases[uid]["category"]
            if draw > 1 and track == BU:
                continue
            row = counts.setdefault(track, Counter())
            row["assigned"] += 1
            req = input_requests(cases[uid],task,plan)
            route = routes.get(sha(req["query"]), (None,None))
            if route[0] != "OK":
                row["preparation_missing"] += 1
                continue
            try:
                mode = branch(task, route[1])
                selection = selectors.get(sha(req[mode]), (None,None))
                if selection[0] != "OK":
                    row["preparation_missing"] += 1
                    continue
                chosen = select(cases[uid],task,route[1],selection[1])
            except (ValueError,KeyError,TypeError):
                row["preparation_missing"] += 1
                continue
            full = task["memories"]
            baseline = full if mode == "style" and chosen else chosen
            widened = full if endpoint(task["query"],len(chosen)) == "FULL" else baseline
            def wire(memory):
                return actor_request(cases[uid],task["query"],memory,cfg,cfg["prompts"]["gepa"])
            old, new = wire(baseline), wire(widened)
            assert actors[sha(old)] == old
            if old == new:
                row["identical"] += 1
            else:
                row["different"] += 1
                found = actors.get(sha(new)) == new
                row["changed_wire_in_archive"] += int(found)
                changed.append(dict(source=uid.split("/")[-1][:8],draw=draw,track=track,in_archive=found))
    assert sum(c["assigned"] for c in counts.values()) == 47
    return dict(counts=counts,changed=changed)


if __name__ == "__main__":
    print(json.dumps(audit(),indent=2))
