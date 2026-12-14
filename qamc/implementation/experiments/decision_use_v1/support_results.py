"""Compare the fixed policy with three controls. --check uses no credentials or private files."""
import argparse
from collections import Counter
import json
from pathlib import Path

from confirmation_results import (TRACKS, CONTROLS, PREVIOUS, HERE, DRAWS, SEED,
                                  require, extension, passed, summary)
from local_scope_results import joint_bootstrap, recovered

POLICY = "3d354eb64c9cdbf08e267832f10b0b5842af6aa0edb60618c30f9d0e3cca41ed"
PROTOCOL = "97187a94bf5dce08bb98ecc792b875652deb065b1fccb0aeccebfc73ba7a7643"


def load(name):
    return json.loads((HERE / (name + ".json")).read_bytes())


def collect(root, out):
    import support_confirm as run
    from panel import shared_memory_groups
    require(run.VERSION == PROTOCOL and run.candidate.LOCK == POLICY, "Protocol changed")
    cards, assignments, index = run.assigned(root)
    folder = out / run.NAME
    manifest = json.loads((folder / "manifest.json").read_bytes())
    require(manifest == dict(policy=run.FINGERPRINT, jobs=assignments), "Manifest mismatch")
    require({p.stem for p in folder.glob("*.json") if p.stem != "manifest"} == set(assignments),
            "The comparison still has unfinished requests")
    private = [json.loads(line) for line in (root / "persist.jsonl").read_bytes().splitlines()]
    clusters = {i: g[0] for g in shared_memory_groups(private) for i in g}
    old = run.b.historical()
    require(len(old) == 199, "Historical controls")
    rows = []
    for i in sorted(old):
        card = cards[i]
        require(card["track"] == old[i]["track"], "Track drift")
        ratings, status, background, optional, repair = [], [], [], [], []
        for k in run.prior.draws(card):
            label = f"{i:03d}-{k}"
            if label not in assignments:
                require(not run.prior.eligible(card["task"], card["sources"]), "Missing routed trial")
                ratings.append(old[i]["draws"]["QAMC"][k])
                status.append("unchanged")
                continue
            record = json.loads((folder / (label + ".json")).read_bytes())
            require((record["i"], record["slot"]) == index[label] == (i, k), "Misaligned draw")
            require(record["input"] == assignments[label] and record["candidate"] == PROTOCOL
                    and record["policy"] == run.FINGERPRINT, "Receipt provenance")
            status.append(record["outcome"])
            ratings.append(record.get("rating"))
            if record.get("optional"):
                optional.append(k)
            if record.get("background"):
                background.append(k)
            if record.get("events"):
                repair.append(k)
        for scores in [ratings, *old[i]["draws"].values()]:
            require(passed(card["track"], scores) == bool(run.b.persist.verdict(card["track"], scores)),
                    "Original evaluator mismatch")
        rows.append(dict(i=i, track=card["track"], controls=old[i]["draws"], ratings=ratings,
                         status=status, optional=optional, background=background, repaired=repair))
    return dict(groups=[clusters[i] for i in range(500)], rows=rows)


def development():
    # Only changed inputs advance to the next intervention. The negative
    # complementary-read test is never part of the evaluated system.
    parent = load("screen")
    table = {r["i"]: list(r["scores"]["checked"]) for r in parent["persist_cases"]}
    fixed, _ = recovered(load("local_recovery")["receipts"])
    table.update({r["i"]: r["ratings"] for r in fixed})
    require(set(table) == set(extension()), "Development coverage")
    for label, scores in load("background")["changes"].items():
        if not label.startswith("rp_"):
            i, k = map(int, label.split("-"))
            table[i][k] = scores["use"]
    decision = load("support")
    require(decision["advance"] and decision["version"] == POLICY, "Unqualified candidate")
    for r in decision["changes"]:
        if not r["label"].startswith("rp_"):
            i, k = map(int, r["label"].split("-"))
            table[i][k] = r["support"]
    track = extension()
    for t in TRACKS:
        count = sum(passed(t, table[i]) for i in table if track[i]["track"] == t)
        require(count == decision["totals"]["support"][t]["hits"], "Development counts")
    return table


def build(data):
    groups = data["groups"]
    require(len(groups) == 500 and len(set(groups)) == 407, "Group count")
    require(all(type(g) is int and 0 <= g <= i and groups[g] == g for i, g in enumerate(groups)),
            "Invalid shared-memory group")
    require(all(groups[r["i"]] == r["group"] for r in load("reserved")["rows"]), "Reserve groups")
    ref = extension()
    dev = development()
    test = []
    counts = Counter()
    events = Counter()
    for r in data["rows"]:
        i, t, grades = r["i"], r["track"], r["ratings"]
        require(i not in ref and 0 <= i < 500 and t in TRACKS, "Task index mismatch")
        require(set(r["controls"]) == set(CONTROLS), "Unrecognized control")
        ref[i] = dict(track=t, draws=r["controls"])
        flags = r["status"]
        require(len(flags) == len(grades), "Trial count")
        if "unchanged" in flags:
            require(set(flags) == {"unchanged"} and grades == r["controls"]["QAMC"], "Reuse")
        for s, mark in zip(grades, flags, strict=True):
            require(mark in ("graded", "unchanged", "invalid_input", "invalid_grade"), "Missing receipt")
            require(mark.startswith("invalid") == (s is None), "Invalid status")
        for field in ("optional", "repaired", "background"):
            require(set(r[field]).issubset(range(len(grades))) and len(set(r[field])) == len(r[field]),
                    "Invalid stage indices")
            events[field] += len(r[field])
        counts.update(flags)
        test.append(dict(i=i, group=groups[i], ratings=grades))
    require(len(test) == 199 and set(ref) == set(range(500)), "Roster")
    require(counts["unchanged"] == 23 and sum(counts.values()) == 441, "Coverage")
    require(sum("unchanged" in r["status"] for r in data["rows"]) == 11, "Unaltered routes")
    require({r["group"] for r in test}.isdisjoint(groups[i] for i in dev), "Memory overlap")
    full = test + [dict(i=i, group=groups[i], ratings=v) for i, v in dev.items()]
    old = json.loads((PREVIOUS / "results.json").read_bytes())
    stats = {}
    for k, rows in (("original", test), ("combined", full)):
        scores = summary(rows, ref, bootstrap=joint_bootstrap)
        # The earlier readout's internal name was "checked". Keep the final variant explicit.
        scores["percent"]["support"] = scores["percent"].pop("checked")
        for track in scores["by_track"].values():
            track["hits"]["support"] = track["hits"].pop("checked")
        for method in CONTROLS:
            for t in TRACKS:
                target = old[k]["methods"][method]["tracks"][t]
                observed = scores["by_track"][t]
                require(target["passes"] == observed["hits"][method] and target["n"] == observed["tasks"],
                        "Historical count mismatch")
        scores["memory_groups"] = len({r["group"] for r in rows})
        if k == "combined":
            # This panel contains development tasks. It cannot validate the selection.
            scores.pop("advance")
        stats[k] = scores
    return dict(policy=POLICY, protocol=PROTOCOL, seed=SEED, draws=DRAWS,
                comparison_status=dict(counts), affected_draws=dict(events), panels=stats, data=data)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path)
    p.add_argument("--out", type=Path)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--save", type=Path)
    mode.add_argument("--check", type=Path)
    a = p.parse_args()
    if a.check:
        saved = json.loads(a.check.read_bytes())
        report = build(saved["data"])
        require(report == saved, "Public summary mismatch")
    else:
        if not a.root or not a.out:
            p.error("Provide --root and --out for the original ledgers")
        report = build(collect(a.root, a.out))
        a.save.write_text(json.dumps(report, indent=1) + "\n", encoding="utf8", newline="\n")
    for panel, summary_data in report["panels"].items():
        print(panel, summary_data["percent"], "advance", summary_data.get("advance"))
        print({m: r["mean"] for m, r in summary_data["paired"].items()})
    print(report["comparison_status"], report["affected_draws"])
