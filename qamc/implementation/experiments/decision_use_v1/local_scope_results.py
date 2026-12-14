"""Join separately versioned input repairs, initial comparisons and the earlier task panel."""
from collections import Counter
from pathlib import Path
from random import Random
import argparse
import json

from confirmation_results import (SEED, HERE, PREVIOUS, TRACKS, CONTROLS, DRAWS, LOCK, passed,
                                  extension, summary, quantiles, require)

VERSION = "d86bd00884cad774a7324f3a212e46c2ac657db0538274f197c67c1be149f906"


def joint_bootstrap(groups, n):
    """Resample whole memory groups across the panel. Some groups span two tracks."""
    keys = sorted({g for t in TRACKS for g in groups[t]})
    cells = [tuple((sum(groups[t].get(g, [])), len(groups[t].get(g, []))) for t in TRACKS)
             for g in keys]
    rng = Random(SEED)
    simulations = {t: [] for t in (*TRACKS, "mean")}
    while len(simulations["mean"]) < n:
        sample = rng.choices(cells, k=len(cells))
        values = []
        for j in range(len(TRACKS)):
            denom = sum(g[j][1] for g in sample)
            if not denom:
                break
            values.append(100 * sum(g[j][0] for g in sample) / denom)
        if len(values) == len(TRACKS):
            for t, v in zip(TRACKS, values, strict=True):
                simulations[t].append(v)
            simulations["mean"].append(sum(values) / len(values))
    return {key: quantiles(v) for key, v in simulations.items()}


def read_new(root, out, compare):
    import local_scope_run as runner
    from paired_jobs import FINGERPRINT
    from panel import shared_memory_groups
    require(runner.VERSION == VERSION, "Changed candidate")
    name = runner.COMPARE if compare else runner.REPAIR
    cards, jobs, index = runner.assign(root.resolve(), name)
    folder = out / name
    manifest = json.loads((folder / "manifest.json").read_bytes())
    require(manifest == dict(policy=FINGERPRINT, jobs=jobs), "Changed manifest")
    require(set(jobs) == {p.stem for p in folder.glob("*.json") if p.stem != "manifest"},
            "Run is incomplete")
    receipts = []
    for label in sorted(jobs):
        row = json.loads((folder / (label + ".json")).read_bytes())
        require((row["i"], row["slot"]) == index[label], "Wrong trial")
        require(row["candidate"] == VERSION and row["input"] == jobs[label]
                and row["policy"] == FINGERPRINT, "Receipt digest")
        require(row["outcome"] in ("graded", "invalid_input", "invalid_grade"), "Missing outcome")
        require((row["outcome"] == "graded") == (row.get("rating") is not None), "Missing rating")
        receipts.append({k: row[k] for k in ("i", "slot", "outcome", "events", "rating") if k in row})
    if not compare:
        return receipts
    raw = [json.loads(line) for line in (root / "persist.jsonl").read_bytes().splitlines()]
    group = {i: g[0] for g in shared_memory_groups(raw) for i in g}
    prior = runner.b.historical()
    original = {i: dict(track=d["track"], draws=d["draws"]) for i, d in prior.items()}
    frozen = json.loads((HERE / "reserved.json").read_bytes())
    require(all(r["group"] == group[r["i"]] for r in frozen["rows"]), "Grouping mismatch")
    require(all(d["track"] == cards[i]["track"] for i, d in original.items()), "Track mismatch")
    affected = sorted(i for i in original if runner.eligible(cards[i]["task"], cards[i]["sources"]))
    return dict(draws=receipts, group=[group[i] for i in range(500)], affected=affected,
                original={str(i): original[i] for i in sorted(original)})


def recovered(receipts):
    old = extension()
    reserved = json.loads((HERE / "reserved.json").read_bytes())
    require(LOCK == reserved["lock"], "Unknown parent")
    work = {(r["i"], r["slot"]): r for r in receipts}
    expected = {(r["i"], k) for r in reserved["rows"]
                for k, status in enumerate(r["outcomes"]) if status == "invalid_input"}
    require(set(work) == expected and len(receipts) == len(expected) == 14, "Repair assignment")
    rows = reserved["rows"]
    restored = Counter()
    for row in rows:
        i = row["i"]
        t = old[i]["track"]
        changed = False
        for k in range(len(row["ratings"])):
            r = work.get((i, k))
            if r:
                require(row["ratings"][k] is None, "Cannot replace a complete grade")
                row["ratings"][k] = r.get("rating")
                row["outcomes"][k] = r["outcome"]
                changed = True
        if changed:
            restored[t] += passed(t, row["ratings"])
    return rows, restored


def repair_summary(receipts):
    rows, restored = recovered(receipts)
    info = summary(rows, extension())
    complete = all(r["outcome"] == "graded" for r in receipts)
    allowed = complete and restored[TRACKS[0]] == 4 and restored[TRACKS[2]] >= 1
    return dict(version=VERSION, development_only=True, receipts=receipts, restored=dict(restored),
                evaluate_199=allowed, revised_counts=info["by_track"], percent=info["percent"])


def comparison(data):
    repair = json.loads((HERE / "local_recovery.json").read_bytes())
    require(repair_summary(repair["receipts"]) == repair and repair["evaluate_199"], "Repair gate")
    amended, _ = recovered(repair["receipts"])
    public = json.loads((HERE / "screen.json").read_bytes())
    group = data["group"]
    old = {int(i): r for i, r in data["original"].items()}
    others = extension()
    require(len(old) == 199 and set(old).isdisjoint(others), "Wrong historical split")
    require(len(group) == 500 and len(set(group)) == 407, "Group count")
    require(all(type(key) is int and 0 <= key <= i and group[key] == key
                for i, key in enumerate(group)), "Invalid group representative")
    require({group[i] for i in old}.isdisjoint(group[i] for i in others), "Shared group")
    new = {(d["i"], d["slot"]): d for d in data["draws"]}
    needed = {(i, k) for i in data["affected"] for k in range(len(old[i]["draws"]["QAMC"]))}
    require(len(set(data["affected"])) == 188, "Unexpected routed count")
    require(set(new) == needed and len(new) == len(data["draws"]) == 418, "Missing draws")
    require(all(r["outcome"] in ("invalid_grade", "invalid_input", "graded")
                and (r["outcome"] == "graded") == (r.get("rating") is not None)
                for r in data["draws"]), "Unexpected completion status")
    test = []
    for i, r in sorted(old.items()):
        ratings = [new[(i, k)].get("rating") if (i, k) in new else s
                   for k, s in enumerate(r["draws"]["QAMC"])]
        test.append(dict(i=i, group=group[i], ratings=ratings))
    dev = []
    for row in public["persist_cases"]:
        i = row["i"]
        require(row["scores"]["v41"] == others[i]["draws"]["QAMC"], "Development drift")
        dev.append(dict(i=i, group=group[i], ratings=row["scores"]["checked"]))
    require(all(row["group"] == group[row["i"]] for row in amended), "Grouping mismatch")
    all_rows = sorted(dev + amended + test, key=lambda r: r["i"])
    require([r["i"] for r in all_rows] == list(range(500)), "Incomplete panel")
    base = json.loads((PREVIOUS / "results.json").read_bytes())
    metrics = {}
    for key, rows in (("original", test), ("combined", all_rows)):
        m = summary(rows, {**old, **others}, bootstrap=joint_bootstrap)
        for method in CONTROLS:
            for t in TRACKS:
                prior = base[key]["methods"][method]["tracks"][t]
                require(m["by_track"][t]["hits"][method] == prior["passes"] and
                        m["by_track"][t]["tasks"] == prior["n"], "Prior score mismatch")
        metrics[key] = m
    events = Counter(e["stage"] for r in data["draws"] for e in r.get("events", []))
    status = Counter(r["outcome"] for r in data["draws"])
    return dict(version=VERSION, seed=SEED, bootstrap_draws=DRAWS, new_outcomes=dict(status),
                local_references=dict(events), metrics=metrics, data=data)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path)
    p.add_argument("--out", type=Path)
    p.add_argument("--compare", action="store_true")
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", type=Path)
    mode.add_argument("--save", type=Path)
    args = p.parse_args()
    if args.check:
        saved = json.loads(args.check.read_bytes())
        result = comparison(saved["data"]) if "data" in saved else repair_summary(saved["receipts"])
        require(result == saved, "Public summary mismatch")
    else:
        if not args.root or not args.out:
            p.error("--root and --out required")
        inputs = read_new(args.root, args.out, args.compare)
        result = comparison(inputs) if args.compare else repair_summary(inputs)
        args.save.write_text(json.dumps(result, indent=1) + "\n", encoding="utf8", newline="\n")
    print(json.dumps({k: v for k, v in result.items() if k not in ("receipts", "data")}))
