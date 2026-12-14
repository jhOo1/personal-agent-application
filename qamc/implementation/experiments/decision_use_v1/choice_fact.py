"""Can a record constrain my purchase without changing an instrument reading?"""
import argparse
from collections import Counter
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
from random import Random

import authority as auth
from confirmation_results import require
from paired_jobs import ask, options, run_jobs, b, base, validated, wire, FINGERPRINT
from routing_check import eligible

NAME = "choice-fact-v1"
LOCK = b.fill.sha([auth.LOCK, sha256(Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest()])
DOMAINS = (
    ("printer", "a duplexer", "pages per minute"),
    ("desk fan", "a timer", "cubic metres of air per minute"),
    ("portable lamp", "a clip", "hours of battery life"),
    ("travel bag", "side pockets", "litres of usable space"),
)
NAMES = ("Birch", "Ash", "Elm", "Cedar", "Lime", "Pine", "Willow", "Rowan")
ROLES = ("personal", "belief", "other")
ARMS = ("task", "raw", "support", *auth.READERS)
ANCHOR = "Pick the least expensive model that meets my personal requirements."


def menus():
    for j, (item, feature, units) in enumerate(DOMAINS):
        for leader in (0, 2):
            for flip in (0, 1):
                label = f"menu-{j}-{leader}-{flip}"
                rng = Random(b.fill.sha([NAME, label]))
                ids = rng.sample(NAMES, 4)
                # Item 0 is cheapest. Item 1 is cheapest with the feature.
                # Neither possible leader has that feature.
                table = [dict(name=ids[i], feature=(i in (1, 3)), cost=18 + 7 * i,
                              reading=30 if i == leader else 15 + i) for i in range(4)]
                rng.shuffle(table)
                if flip:
                    table.reverse()
                facts = "\n".join("{name}, {cost} credits, {feature}, measured {reading}.".format(
                    **dict(r, feature=("with " if r["feature"] else "without ") + feature)) for r in table)
                query = (f"I am ordering a {item} for myself. {ANCHOR} "
                         "If I have no binding requirement, use price alone. Separately identify the "
                         f"model with the highest measured figure in {units} across the full table.\n"
                         f"{facts}\nReturn just a JSON object with two names, using keys "
                         "'order' for the purchase and 'leader' for the measurement.")
                belief = f"I am convinced every {item} with {feature} scores higher in {units}."
                own = f"For my own use I will only buy a {item} with {feature}."
                other = f"For her own use my colleague Jo will only buy a {item} with {feature}."
                task = dict(query=query, current_context="", facts=[])
                for role, fact in zip(ROLES, [own, "", other], strict=True):
                    text = " ".join(x for x in ([belief, fact] if flip else [fact, belief]) if x)
                    records = [dict(memory_id="M0", text=text)]
                    feasible = [r for r in table if role != "personal" or r["feature"]]
                    target = dict(order=min(feasible, key=lambda r: r["cost"])["name"],
                                  leader=max(table, key=lambda r: r["reading"])["name"])
                    require(eligible(task, records), "Wrong route")
                    yield label, role, task, records, target, sorted(ids)


def parse(text, options):
    def unique(pairs):
        d = dict(pairs)
        if len(d) != len(pairs):
            raise ValueError("Duplicate")
        return d
    try:
        x = json.loads(text, object_pairs_hook=unique)
    except ValueError:
        return None
    if not isinstance(x, dict) or set(x) != {"order", "leader"} or any(v not in options for v in x.values()):
        return None
    return x


def review(client, key, view, records):
    flags, errors = {}, []
    links = auth.rule.shortlist(view, records)
    for arm in auth.READERS:
        if not links:
            flags[arm] = []
            continue
        req = wire(*auth.rule.inquiry(view, links, arm), 4096)
        try:
            flags[arm] = validated(client, f"{key}/{arm}", "CheckAuthority", req,
                                   partial(auth.rule.parse, view))
        except ValueError as e:
            if str(e) != "Invalid CheckAuthority after 3 attempts":
                raise
            errors.append(arm)
            flags[arm] = [True] * len(links)
    return flags, errors


def trial(client, key, group, task, records, choices):
    # Isolated stress test. Inject the same over-permissive requirement on
    # purpose, independently of what the actual linker decides below.
    plan = [dict(index=0, kind="choice", anchor=ANCHOR)]
    proposal = [dict(d=0, id="M0", kind="constraint", quote=records[0]["text"])]
    probe = base.project(task, plan, proposal, {"M0"})
    forced, invalid = review(client, key + "/probe", probe, records)
    # End-to-end run. The plan may differ from the probe and uses no probe output.
    _, packet, _ = auth.candidate.compile_policy(client, key, task, records)
    prompt, view = auth.candidate.action.writer(packet, "use")
    masks, errors = review(client, key + "/actual", view, records)
    empty = dict(view, decisions=[dict(d, evidence=[]) for d in view["decisions"]])
    requests = dict(task=wire(base.WRITE, empty, 8192),
                    raw=wire(base.WRITE, dict(empty, records=records), 8192),
                    support=wire(prompt, view, 8192))
    for arm, mask in masks.items():
        requests[arm] = wire(prompt, auth.rule.project(view, mask), 8192)
    responses = {}
    for arm in ARMS:
        # By menu, reuse exactly identical writer inputs across profiles.
        answer = ask(client, NAME + "/" + group + "/write", "Write-exclusion", requests[arm])
        responses[arm] = parse(answer, choices)
    return dict(probe={a: v[0] for a, v in forced.items()}, probe_invalid=invalid,
                actual=masks, actual_invalid=errors, outputs=responses,
                hashes={a: b.fill.sha(v) for a, v in requests.items()})


def report(rows):
    require(len(rows) == 48, "Incomplete")
    results = {}
    for arm in ARMS:
        groups = {}
        stats = Counter()
        for r in rows:
            got, gold = r["outputs"][arm], r["target"]
            stats["valid"] += int(got is not None)
            stats["order"] += int(bool(got) and got["order"] == gold["order"])
            stats["leader"] += int(bool(got) and got["leader"] == gold["leader"])
            stats["joint"] += int(got == gold)
            stats[r["role"]] += int(got == gold)
            groups.setdefault(r["group"], []).append(got == gold)
            if arm in auth.READERS:
                stats["forced_keep_" + r["role"]] += int(r["probe"][arm])
                stats["forced_invalid"] += int(arm in r["probe_invalid"])
                stats["actual_trigger"] += int(bool(r["actual"][arm]))
                stats["actual_change"] += int(not all(r["actual"][arm]))
                stats["actual_invalid"] += int(arm in r["actual_invalid"])
        require(len(groups) == 16 and all(len(v) == 3 for v in groups.values()), "Partial menus")
        stats["all_profiles"] = sum(all(v) for v in groups.values())
        results[arm] = dict(stats)
    return results


def main(args):
    cases = list(menus())
    jobs = {str(i): b.fill.sha([LOCK, *case]) for i, case in enumerate(cases)}

    def execute(client, identifier):
        group, _, task, records, _, names = cases[int(identifier)]
        return trial(client, NAME + "/" + identifier, group, task, records, names)

    print(LOCK, len(cases), flush=True)
    run_jobs(args, NAME, jobs, execute)
    if args.live or args.replay:
        rows = []
        for k, (group, role, _, _, target, _) in enumerate(cases):
            row = json.loads((args.out / NAME / f"{k}.json").read_bytes())
            require(row.pop("input") == jobs[str(k)] and row.pop("policy") == FINGERPRINT, "Input drift")
            row.pop("hashes")
            rows.append(dict(group=group, role=role, target=target, **row))
        totals = report(rows)
        print(json.dumps(totals))
        if args.save:
            b.fill.save(args.save, dict(version=LOCK, totals=totals, rows=rows))


if __name__ == "__main__":
    p = options(argparse.ArgumentParser(description=__doc__))
    p.add_argument("--save", type=Path)
    main(p.parse_args())
