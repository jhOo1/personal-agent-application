"""Join exact packet replays for the activation, unrestricted and isolated alternatives."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json

from exclusions import NAME, b, census, labelof, policy_input, local_client, restrict
from advice import cases, readout, FIELDS

ARMS = ("v41", "active", "any", "isolated", "checked")


def route_table(root, out, assets):
    local = local_client(out)
    decisions = {}
    for key, task, sources, _ in census(root, assets):
        current, scoped, candidates = policy_input(local, key, task, sources)
        old = restrict(local, key, task, sources)[0]
        source_ids = {e["source"] for d in scoped["decisions"] for e in d["evidence"]}
        arm = "scoped" if current == old["scoped"] else "bound"
        assert current == old[arm]
        use = "scoped" if candidates else arm
        decisions[key] = dict(active=arm, any=use, isolated=use if len(source_ids) == 1 else arm,
                              checked="new" if candidates else arm)
    return decisions


def join(root, out, assets):
    # Each arm is determined by public inputs and archived reader calls.
    decisions = route_table(root, out, assets)
    assert sum(v["checked"] == "new" for v in decisions.values()) == 40
    baseline = json.loads((Path(__file__).parent / "binding.json").read_bytes())
    data = cases(assets)
    advice = readout(out, {k: b.fill.sha(v) for k, v in data.items()})
    made = Counter()

    def outcome(key, arm, reference):
        branch = decisions[key][arm]
        if branch == "new":
            row = json.loads((out / NAME / (labelof(key) + ".json")).read_bytes())
            assert row["key"] == key
            made["requests"] += 1
            made["new_packets"] += int(row["reuse"] is None)
            made["validated"] += int(row["accepted"] > 0)
            if row["reuse"]:
                assert reference[row["reuse"]] == row["metrics"]
            return row["metrics"]
        return reference[branch]

    for row in baseline["cases"]:
        initial = row["ratings"]
        row["scores"] = {"v41": initial["QAMC"], "MemGate": initial["MEMGATE"]}
        for arm in ARMS[1:]:
            ratings = []
            for k, vote in enumerate(initial["QAMC"]):
                key = f"{row['i']:03d}-{k}"
                existing = {name: scores[k] for name, scores in initial.items()}
                assert row["routed"] == (key in decisions)
                value = outcome(key, arm, existing) if row["routed"] else vote
                ratings.append(b.settle.checked_score(row["track"], value))
            row["scores"][arm] = ratings
    for row in advice:
        key = "rp/" + row["label"]
        prior = row["metrics"].copy()
        for arm in ARMS[1:]:
            row["metrics"][arm] = outcome(key, arm, prior)
        for a in ARMS:
            assert set(row["metrics"][a]) == set(FIELDS)
            assert None not in row["metrics"][a].values()
    assert made["requests"] == 40
    return baseline["cases"], advice, dict(made)


def persist(cases):
    results = {}
    for t in b.persist.TRACKS:
        group = [r for r in cases if r["track"] == t]
        methods = (*ARMS, "MemGate")
        hits = [{m: int(b.persist.verdict(t, r["scores"][m])) for m in methods} for r in group]
        counts = {m: sum(h[m] for h in hits) for m in methods}
        pairs = {}
        for arm in ARMS[1:]:
            delta = [h[arm] - h["v41"] for h in hits]
            pairs[arm] = [delta.count(1), delta.count(-1)]
        results[t] = dict(n=len(group), hits=counts, gains_losses=pairs)
    means = {m: round(sum(g["hits"][m] / g["n"] for g in results.values()) * 100 / 3, 4)
             for m in methods}
    return dict(tracks=results, means=means)


def advice_scores(rows):
    stats = {}
    for group in ("all", "single", "multi", "explicit", "implicit"):
        sub = [r for r in rows if group == "all" or group in r["label"].split("-")]
        totals, pairs = {}, {}
        for arm in ARMS:
            totals[arm] = {f: sum(row["metrics"][arm][f] for row in sub) for f in FIELDS}
            delta = [r["metrics"][arm]["Macro"] - r["metrics"]["v41"]["Macro"] for r in sub]
            pairs[arm] = [delta.count(1), delta.count(-1)]
        stats[group] = dict(n=len(sub), positions=sum(r["positions"] for r in sub),
                            totals=totals, gains_losses=pairs)
    return stats


def choose(p, a):
    scores = a["all"]["totals"]
    valid = []
    for m in ("isolated", "checked"):
        ok = all(g["hits"][m] >= g["hits"]["v41"] for g in p["tracks"].values())
        ok &= p["means"][m] > p["means"]["MemGate"]
        ok &= all(scores[m][f] >= scores["v41"][f] for f in ("Macro", "Micro"))
        ok &= all(scores[m][f] <= scores["v41"][f] for f in ("UPB", "Judge"))
        if ok:
            valid.append(m)
    if valid:
        return max(valid, key=lambda m: (scores[m]["Macro"], -scores[m]["Judge"], m == "isolated"))
    return None


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for item in ("root", "out", "assets"):
        p.add_argument(item, type=Path)
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    pc, ac, counts = join(args.root.resolve(), args.out.resolve(), args.assets.resolve())
    pb = persist(pc)
    rp = advice_scores(ac)
    decision = choose(pb, rp)
    print("PersistBench", pb)
    print("RPEval", rp["all"])
    print("candidate", decision, "checked", counts)
    if args.save:
        result = dict(candidate=decision, verified_calls=counts, persist=pb, advice=rp)
        # Each case contains only benchmark indices and numeric outcomes.
        result["persist_cases"] = [{"i": row["i"], "scores": row["scores"]} for row in pc]
        result["advice_cases"] = [{"label": row["label"], "positions": row["positions"],
                                  "scores": row["metrics"]} for row in ac]
        contents = json.dumps(result, separators=(",", ":")).replace('},{"i":', '},\n{"i":')
        contents = contents.replace('},{"label":', '},\n{"label":')
        assert json.loads(contents) == result
        args.save.write_text(contents + "\n", encoding="utf8", newline="\n")
