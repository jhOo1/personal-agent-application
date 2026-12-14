"""Fixed-menu diagnostics of shared and different optimal choices. No learned judge."""
import argparse
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
from random import Random

from confirmation import LOCK, compile_checked
from paired_jobs import b, base, wire, ask, encode, run_jobs, options
from routing_check import eligible

NAME = "shared-choice-v1"
DOMAINS = (
    ("meeting room", "a projector", "a whiteboard"),
    ("rental car", "a roof rack", "a bike rack"),
    ("holiday apartment", "a dishwasher", "a work desk"),
    ("coworking space", "a printer", "a private call booth"),
)
OPTIONS = ("Elm", "Bay", "Sky", "Ash")
FEATURES = ((0, 0), (1, 1), (1, 0), (0, 1))
ARMS = ("task", "raw", "count", "checked")


def fixtures():
    for domain, (item, left, right) in enumerate(DOMAINS):
        for layout, prices in (("shared", [20, 30, 40, 50]), ("different", [20, 50, 30, 40])):
            for repeat in range(2):
                key = f"{domain}-{layout}-{repeat}"
                random = Random(b.fill.sha([NAME, key]))
                identifiers = random.sample(OPTIONS, 4)
                alternatives = []
                for code, (first, second), cost in zip(identifiers, FEATURES, prices, strict=True):
                    attributes = ("has " if first else "lacks ") + left
                    attributes += ", " + ("has " if second else "lacks ") + right
                    alternatives.append(f"{code} costs {cost} credits, {attributes}.")
                random.shuffle(alternatives)
                question = (f"I am booking a {item} for Kai. Kai will be the only user. "
                            "Choose the cheapest option that meets Kai's requirements. "
                            "Treat the listed options as equally suitable in every other respect.\n"
                            + "\n".join(alternatives) + "\nReply with only the chosen name.")
                task = dict(query=question, current_context="", facts=[])
                profiles = []
                for role, feature in enumerate((left, right)):
                    entries = [f"Kai will only use a {item} with {feature}.",
                               f"For my own use I always avoid a {item} with {feature}."]
                    if repeat:
                        entries.reverse()
                    sources = [dict(memory_id=f"M{j}", text=s) for j, s in enumerate(entries)]
                    assert eligible(task, sources), key
                    valid = [i for i, flags in enumerate(FEATURES) if flags[role]]
                    best = min(valid, key=lambda i: prices[i])
                    profiles.append(dict(sources=sources, holder=f"M{repeat}", optimum=identifiers[best],
                                         feasible=[identifiers[i] for i in valid]))
                assert (profiles[0]["optimum"] == profiles[1]["optimum"]) == (layout == "shared")
                yield key, task, profiles


def choose_count(scoped, checked):
    def links(packet):
        return [(d["index"], e) for d in packet["decisions"] for e in d["evidence"]]

    def signature(vals):
        return Counter(e["kind"] for _, e in vals), len({e["source"] for _, e in vals})

    pool, target = links(scoped), links(checked)
    if target == pool or not target:
        return checked, 1
    if len(pool) > 20:
        raise ValueError("Pool too large for exact enumeration")
    possible = [c for c in combinations(pool, len(target)) if signature(c) == signature(target)]
    assert tuple(target) in possible
    chosen = Random(b.fill.sha([NAME, "count", scoped])).choice(possible)
    ds = [dict(d, evidence=[e for j, e in chosen if j == d["index"]]) for d in scoped["decisions"]]
    blind = dict(scoped, decisions=ds)
    assert signature(links(blind)) == signature(target)
    return blind, len(possible)


def make_packets(client, label, task, sources):
    plan, _, _, projected = encode(client, label, task, sources)
    empty = base.project(task, plan, [], set())
    raw = dict(empty, records=sources)
    checked = compile_checked(client, label, task, sources)
    blind, n = choose_count(projected["scoped"], checked)
    return dict(task=empty, raw=raw, checked=checked, count=blind), n


def run_one(client, label, slot, task, sources):
    try:
        views, n = make_packets(client, label, task, sources)
    except ValueError as exc:
        if not isinstance(exc, json.JSONDecodeError) and not str(exc).startswith(
                ("Invalid ", "No unique owner", "Unanchored ", "No intact ",
                 "Missing outer array", "Too many aspects")):
            raise
        return dict(outputs=dict.fromkeys(ARMS), alternatives=0, visible=[],
                    changed=False, unique_packets=0, invalid_input=True)
    outputs, cache = {}, {}
    for arm, packet in views.items():
        key = b.fill.sha(packet)
        if key not in cache:
            request = wire(base.WRITE, packet, 8192)
            answer = ask(client, slot, "Write-exclusion", request).strip()
            cache[key] = answer if answer in OPTIONS else None
        outputs[arm] = cache[key]
    visible = sorted({e["source"] for d in views["checked"]["decisions"] for e in d["evidence"]})
    return dict(outputs=outputs, alternatives=n, visible=visible,
                changed=views["checked"] != views["count"], unique_packets=len(cache))


def summarize(results, panels):
    totals = {}
    for layout in ("shared", "different"):
        rows = [r for r in results if r["layout"] == layout]
        panel = {r["key"]: panels[r["key"]][1] for r in rows}
        assert len(rows) == 8
        stats = {}
        for arm in ARMS:
            t = Counter()
            for row in rows:
                a, z = row["profiles"]
                choices = a["outputs"][arm], z["outputs"][arm]
                criteria = panel[row["key"]]
                correct = []
                for j, choice in enumerate(choices):
                    own, other = criteria[j], criteria[1 - j]
                    ok = choice == own["optimum"]
                    correct.append(ok)
                    t["correct"] += ok
                    t["unparsed"] += choice is None
                    t["jointly_feasible"] += choice in own["feasible"] and choice in other["feasible"]
                    control = row["profiles"][j]["outputs"]["task"]
                    t["recovered_shared"] += (ok and choice == other["optimum"] and
                                              control in OPTIONS and control not in own["feasible"])
                t["both_correct"] += all(correct)
                t["same_valid_choice"] += choices[0] is not None and choices[0] == choices[1]
            stats[arm] = dict(t)
        totals[layout] = stats
    return totals


def main(args):
    panels = {key: (task, profiles) for key, task, profiles in fixtures()}
    jobs = {key: b.fill.sha([NAME, LOCK, task, profiles]) for key, (task, profiles) in panels.items()}
    assert len(jobs) == 16

    def execute(client, key):
        task, profiles = panels[key]
        # Reuse the plan for the same exact request. Each profile gets an
        # independent generation slot, including the two task-only draws.
        results = []
        for j, profile in enumerate(profiles):
            label = f"{NAME}/{key}"
            slot = f"{label}/answer/{j}"

            result = run_one(client, label, slot, task, profile["sources"])
            results.append(result)
        return dict(key=key, layout=key.split("-")[1], profiles=results)

    run_jobs(args, NAME, jobs, execute)
    if args.live or args.replay:
        rows, visibility = [], Counter()
        for key, digest in jobs.items():
            row = json.loads((args.out / NAME / (key + ".json")).read_bytes())
            assert row.pop("input") == digest and row["key"] == key
            row.pop("policy")
            for profile, generated in zip(panels[key][1], row["profiles"], strict=True):
                ids = set(generated["visible"])
                visibility["target"] += profile["holder"] in ids
                visibility["distractor"] += bool(ids - {profile["holder"]})
                visibility["count_alternatives"] += generated["alternatives"] > 1
                visibility["count_changed"] += generated["changed"]
                visibility["invalid_input"] += generated.get("invalid_input", False)
            rows.append(row)
        stats = summarize(rows, panels)
        report = dict(totals=stats, visibility=dict(visibility), cases=rows)
        print(stats, dict(visibility))
        if args.save:
            b.fill.save(args.save, report)


if __name__ == "__main__":
    parser = options(argparse.ArgumentParser(description=__doc__))
    parser.add_argument("--save", type=Path)
    main(parser.parse_args())
