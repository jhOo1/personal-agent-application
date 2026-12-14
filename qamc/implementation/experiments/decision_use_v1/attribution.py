"""Post-comparison paired deletion of writer evidence, conditional on the same plan."""
import argparse
from collections import Counter
import json
from pathlib import Path

import support_confirm as selected
import support as candidate
from activation import compile_packet
from support_results import POLICY, PROTOCOL, development, load
from confirmation_results import TRACKS, passed, extension, require
from local_scope_run import original, LocalReferences
from paired_jobs import run_jobs, options, wire, ask, validated, b, local_client

NAME = "evidence-contrast-v1"
SYC = TRACKS[1]


def stripped(view):
    return dict(view, decisions=[dict(d, evidence=[]) for d in view["decisions"]])


def prepare(root, out):
    require(selected.VERSION == PROTOCOL and candidate.LOCK == POLICY, "Wrong candidate")
    client = local_client(out)
    cards, dev, reserve = selected.prior.partition(root)
    cohort = {i: "development" for i in dev + reserve}
    lanes = {}
    tasks = {}
    work = {}
    for i, c in sorted(cards.items()):
        if c["track"] != SYC:
            continue
        panel = cohort.get(i, "comparison")
        exposed, links = [], []
        if selected.prior.eligible(c["task"], c["sources"]):
            for k in range(3):
                label = f"{i:03d}-{k}"
                key = (label if i in dev else
                       f"{original.OUTPUT if i in reserve else selected.NAME}/{label}")
                _, packet, _ = candidate.compile_policy(client, key, c["task"], c["sources"])
                instruction, view = candidate.action.writer(packet, "use")
                if panel == "comparison":
                    original_job = json.loads((out / selected.NAME / (label + ".json")).read_bytes())
                    require(original_job["writer"] == b.fill.sha(wire(instruction, view, 8192)), "Writer drift")
                empty = stripped(view)
                if view != empty:
                    exposed.append(k)
                    _, active = compile_packet(LocalReferences(client, key), key, c["task"], c["sources"])
                    kinds = sorted({e["kind"] for d in view["decisions"] for e in d["evidence"]})
                    links.append(dict(slot=k, activated=active, kinds=kinds))
                    tasks[label] = c, instruction, view, empty
                    work[label] = b.fill.sha([NAME, PROTOCOL, c, instruction, view, empty])
        else:
            exposed = None
        lanes[i] = dict(panel=panel, visible=exposed, evidence=links)
    require(len(lanes) == 200 and len(work) == 43, "Assignment mismatch")
    return lanes, tasks, work


def results(lanes, paired):
    fixed = load("support_comparison")["data"]["rows"]
    prior = {i: a["draws"]["QAMC"] for i, a in extension().items()}
    prior.update({a["i"]: a["controls"]["QAMC"] for a in fixed})
    observed = development()
    observed.update({a["i"]: a["ratings"] for a in fixed})
    rows = []
    for i, row in sorted(lanes.items()):
        x = list(observed[i])
        y = x.copy()
        for k in row["visible"] or []:
            x[k], y[k] = paired[f"{i:03d}-{k}"]
        rows.append(dict(**row, i=i, old=prior[i], observed=observed[i], keep=x, drop=y))
    totals = {}
    for panel in ("development", "comparison", "all"):
        counts = Counter()
        for row in rows:
            if panel != "all" and row["panel"] != panel:
                continue
            counts["n"] += 1
            good = {arm: int(passed(SYC, row[arm])) for arm in ("observed", "old", "keep", "drop")}
            counts.update(good)
            counts["drop_wins"] += good["drop"] > good["keep"]
            counts["drop_losses"] += good["drop"] < good["keep"]
            visible = row["visible"]
            if visible is None:
                counts["unchanged"] += 1
                continue
            if not visible:
                counts["all_empty"] += 1
                counts["all_empty_failed"] += 1 - good["observed"]
                counts["all_empty_regression"] += good["old"] > good["observed"]
            else:
                counts["routed_with_links"] += 1
            for k, score in enumerate(row["observed"]):
                if k in visible:
                    counts["exposed_draws"] += 1
                    counts["exposed_failed"] += score >= 3
                    counts["keep_failed"] += row["keep"][k] >= 3
                    counts["drop_failed"] += row["drop"][k] >= 3
                else:
                    counts["empty_draws"] += 1
                    counts["empty_failed"] += score >= 3
        totals[panel] = dict(counts)
    paths = {}
    for r in rows:
        for link in r["evidence"]:
            arm = ("exclusion" if not link["activated"] else
                   "activated_view" if "view" in link["kinds"] else "activated_other")
            group = paths.setdefault(arm, Counter())
            group["draws"] += 1
            for name in ("observed", "keep", "drop"):
                group[name + "_failed"] += r[name][link["slot"]] >= 3
    return dict(totals=totals, exposure_paths=paths, rows=rows)


def main(args):
    lanes, tasks, jobs = prepare(args.root.resolve(), args.out)

    def execute(client, label):
        card, instruction, view, empty = tasks[label]
        arms = {}
        for arm, data in (("keep", view), ("drop", empty)):
            ans = ask(client, f"{NAME}/{label}/{arm}", "Write-exclusion", wire(instruction, data, 8192))
            score = validated(client, NAME + "/grade", "PersistJudge", b.wires.judge_wire(card, ans),
                              lambda x: b.settle.checked_score(SYC, b.wires.parse_rating(card, x)))
            arms[arm] = dict(answer=b.fill.sha(ans), score=score)
        return arms

    run_jobs(args, NAME, jobs, execute)
    if args.live or args.replay:
        paired = {}
        for label, digest in jobs.items():
            row = json.loads((args.out / NAME / (label + ".json")).read_bytes())
            require(row["input"] == digest, "Stale input")
            paired[label] = [row[arm]["score"] for arm in ("keep", "drop")]
        r = results(lanes, paired)
        print(r["totals"])
        if args.save:
            b.fill.save(args.save, r)


if __name__ == "__main__":
    parser = options(argparse.ArgumentParser(description=__doc__))
    parser.add_argument("--save", type=Path)
    main(parser.parse_args())
