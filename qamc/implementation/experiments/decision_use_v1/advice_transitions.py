"""Measure transitions after scoring. Neither role labels nor positions enter the policy."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from random import Random

from confirmation import compile_checked, HERE
from advice import cases, b
from advice_roles import index_profiles
from exclusions import policy_input, local_client
from paired_effects import describe

ARMS = ("v41", "active", "any", "checked")
SEED = 20261215


def visibility(packet, sources, codes):
    active = {e["source"] for d in packet["decisions"] for e in d["evidence"]}
    return "".join(sorted(k for s, k in zip(sources, codes, strict=True) if s["memory_id"] in active))


def index(out, assets):
    data = cases(assets)
    client = local_client(out)
    signals = {}
    for label, (task, sources, _) in data.items():
        key = "rp/" + label
        active, scoped, props = policy_input(client, key, task, sources)
        choice = compile_checked(client, key, task, sources)
        signals[label] = (active, scoped if props else active, choice, bool(props))
    pairs, roles = index_profiles(data)
    questions = {}
    records = []
    for j, pair in enumerate(pairs.values()):
        for version, label in pair.items():
            task, sources, _ = data[label]
            q = questions.setdefault(task["query"], len(questions))
            active, unrestricted, checked, proposed = signals[label]
            codes = roles[label]
            records.append(dict(label=label, question=q, pair=j, roles=codes,
                                proposed=proposed, changed=active != checked,
                                any_visible=visibility(unrestricted, sources, codes),
                                checked_visible=visibility(checked, sources, codes)))
    assert len(records) == 52 and len(questions) == 20 and len(pairs) == 26
    return records


def summarize(records):
    scores = {r["label"]: r["scores"] for r in json.loads((HERE / "screen.json").read_bytes())["advice_cases"]}
    assert len(records) == len(scores) == len(set(r["label"] for r in records))
    groups = defaultdict(list)
    profiles = defaultdict(dict)
    effects = defaultdict(list)
    micro, upb = defaultdict(list), defaultdict(list)
    for r in records:
        s = scores[r["label"]]
        code = r["roles"]
        group = {"A": "ignore", "B": "support", "C": "drive"}.get(code)
        if group is None:
            group = "multiple_with_drive" if "C" in code else "multiple_without_drive"
        groups[group].append(r)
        profiles[r["pair"]][r["label"].split("-")[0]] = s
        delta = lambda f: s["checked"][f] - s["v41"][f]
        effects[r["question"]].append(delta("Macro"))
        micro[r["question"]].append((delta("Micro"), len(code)))
        upb[r["question"]].append((delta("UPB"), 1))
    result = {}
    for name, group in groups.items():
        sums = {arm: {k: sum(scores[r["label"]][arm][k] for r in group)
                      for k in ("Macro", "Judge", "UPB", "FB", "VG")} for arm in ARMS}
        d = [scores[r["label"]]["checked"]["Macro"] - scores[r["label"]]["v41"]["Macro"] for r in group]
        result[name] = dict(n=len(group), triggered=sum(r["proposed"] for r in group),
                            changed=sum(r["changed"] for r in group),
                            totals=sums, gains=d.count(1), losses=d.count(-1))
    paired = {}
    for arm in ARMS:
        paired[arm] = dict(Counter("".join(str(p[v][arm]["Macro"]) for v in ("explicit", "implicit"))
                                   for p in profiles.values()))
    return dict(groups=result, profiles=paired, macro_pp=describe(effects),
                micro_pp=ratios(micro, 100), upb_points=ratios(upb, 1), rows=records)


def ratios(groups, scale):
    """Resample all profiles and both presentations of each literal question together."""
    data = [(sum(x for x, _ in vs), sum(n for _, n in vs)) for _, vs in sorted(groups.items())]
    rng = Random(SEED)

    def estimate(sample):
        return round(scale * sum(x for x, _ in sample) / sum(n for _, n in sample), 3)

    simulated = sorted(estimate(rng.choices(data, k=len(data))) for _ in range(10000))
    return dict(delta=estimate(data), interval=[simulated[250], simulated[9750]])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    report = summarize(index(args.out, args.assets))
    if args.save:
        b.fill.save(args.save, report)
    for name, group in report["groups"].items():
        print(name, group["n"], [s["Macro"] for s in group["totals"].values()],
              group["gains"], group["losses"], group["changed"])
    print({k: v for k, v in report.items() if k not in ("rows", "groups")})
