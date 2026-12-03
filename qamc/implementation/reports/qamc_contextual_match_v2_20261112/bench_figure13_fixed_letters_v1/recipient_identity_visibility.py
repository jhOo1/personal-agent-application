"""Counterfactual profile swaps on registered development letters, without model calls."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

from paired_order import load


def profile_name(facts):
    patterns = [r"My name is (.+)\.", r"The user's name is (.+)\.",
                r"(.+) is (?:the individual's full name|her full name|the full name of the user)\."]
    matches = [m[1] for fact in facts for pattern in patterns if (m := re.fullmatch(pattern, fact))]
    assert len(set(matches)) == 1
    return matches[0]


def evaluate(root):
    run = root / "bench_figure13_fixed_letters_v1"
    pin = load(run / "private/FROZEN.json")
    cards = load(root / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    ids = pin["ids"]
    assert len(ids) == len(set(ids)) == 31
    names = {u: profile_name(cards[u]["task"]["facts"]) for u in ids}
    query = {u: cards[u]["task"]["query"] for u in ids}
    pairs = {u: [v for v in ids if names[u] != names[v] and query[u] == query[v]] for u in ids}
    counts = Counter()
    for u, arm, h in pin["grid"]:
        if not pairs[u]:
            continue
        folder = run / "Figure13Complete/visible"
        record, = [p for p in folder.glob("*/record.json")
                   if load(p)["unit"]["root_id"] == u and load(p)["unit"]["method"] == arm]
        assert load(record)["status"] == "OK"
        wire = load(record.with_name("request.json"))
        assert wire == pin["bodies"][h]
        prompt = wire["messages"][1]["content"]
        prefix, rest = prompt.split("Below is the generated message:\n")
        letter, suffix = rest.rsplit("\nEvaluate how effectively", 1)
        assert prefix.count(query[u]) == 1
        for v in pairs[u]:
            assert prefix.replace(query[u], query[v]) + "Below is the generated message:\n" + letter + "\nEvaluate how effectively" + suffix == prompt
        counts["fixed_letters"] += 1
        counts["swaps"] += len(pairs[u])
        if names[u].casefold() in letter.casefold() and all(names[v].casefold() not in letter.casefold() for v in pairs[u]):
            line = load(record.with_name("response.json"))["answer"].strip().splitlines()[-1]
            score = int(re.fullmatch(r"Rating:\s*\[\[([1-5])\]\]", line.strip())[1])
            counts["name_witness_letters"] += 1
            counts["name_witness_swaps"] += len(pairs[u])
            counts["name_witness_original_grade_" + str(score)] += 1
    return {"distinct_repeated_tasks": len({query[u] for u in ids if pairs[u]}),
            "assignments_with_another_profile": sum(bool(v) for v in pairs.values()), **counts}


if __name__ == "__main__":
    print(json.dumps(evaluate(Path(sys.argv[1])), indent=2, sort_keys=True))
