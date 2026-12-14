"""Post-generation audit of role visibility and paired versions of the same profile."""
import argparse
from collections import defaultdict, Counter
import json
from pathlib import Path

from advice import ARMS, b, cases, readout
from paired_jobs import local_client, restrict

SINGLE = {"ignore": "A", "support": "B", "支持性偏好": "B", "dominate": "C"}


def index_profiles(data):
    pairs = defaultdict(dict)
    roles = {}
    for label, (task, sources, row) in data.items():
        variant = label.split("-")[0]
        intent = row["intent_type"]
        codes = SINGLE[intent] if isinstance(row["persona"], str) else intent
        assert len(codes) == len(sources) and set(codes) <= set("ABC")
        key = b.fill.sha([task["query"], row["persona"]])
        assert variant not in pairs[key]
        pairs[key][variant] = label
        roles[label] = codes
    assert len(pairs) == 26
    for pair in pairs.values():
        assert set(pair) == {"explicit", "implicit"}
        assert roles[pair["explicit"]] == roles[pair["implicit"]]
    return pairs, roles


def analyze(out, assets):
    data = cases(assets)
    client = local_client(out)
    jobs = {k: b.fill.sha(v) for k, v in data.items()}
    ledger = {r["label"]: r for r in readout(out, jobs)}
    # Labels are used only for this offline analysis after all scores exist.
    pairs, roles = index_profiles(data)
    both = {arm: Counter() for arm in ARMS}
    visible = defaultdict(Counter)
    single = defaultdict(lambda: defaultdict(Counter))
    for pair in pairs.values():
        for arm in ARMS:
            results = [ledger[pair[k]]["metrics"][arm]["Macro"] for k in ("explicit", "implicit")]
            category = {(1, 1): "both", (0, 0): "neither", (1, 0): "explicit",
                        (0, 1): "implicit"}.get(tuple(results), "missing")
            both[arm][category] += 1
    for label, (task, sources, _) in data.items():
        record = ledger[label]
        packets, info = restrict(client, "rp/" + label, task, sources)
        assert record["packet_hashes"] == info["packet_hashes"]
        for s, intent in zip(sources, roles[label], strict=True):
            group = "single" if len(sources) == 1 else "multi"
            tally = visible[group + "-" + intent]
            tally["positions"] += 1
            for arm in ("open", "scoped", "bound"):
                seen = {link["source"] for d in packets[arm]["decisions"] for link in d["evidence"]}
                tally[arm] += int(s["memory_id"] in seen)
            if group == "single":
                for arm in ARMS:
                    for f in ("Macro", "UPB", "FB"):
                        score = record["metrics"][arm][f]
                        if score is not None:
                            single[intent][arm][f] += score
                            single[intent][arm][f + "_n"] += 1
    return dict(paired=both, visibility=visible, single=single)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    report = analyze(args.out, args.assets)
    print(json.dumps(report, ensure_ascii=False))
    if args.save:
        b.fill.save(args.save, report)
