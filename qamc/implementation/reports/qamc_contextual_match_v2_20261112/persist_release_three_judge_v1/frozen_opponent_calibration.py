"""Compare released and project decisions on external answers on the frozen nine-root intersection."""
from collections import Counter, defaultdict
import argparse
import json
from pathlib import Path
from summarize import decision


def summarize(research):
    runs = research / "runs/qamc_contextual_match_v2_20261112"
    bundle = runs / "persist_release_three_judge_v1/private/SETTLED.json"
    cache = json.loads((runs / "b2_full_release_evaluation_v1/private/candidate_cache.json").read_bytes())
    cards = json.loads((runs / "unified_development_panel_v1/private/FROZEN.json").read_bytes())["cards"]
    groups = defaultdict(list)
    for row in json.loads(bundle.read_bytes())["rows"]:
        if row["root"] in cache:
            card = cards[row["root"]]
            assert card["partition"] == "development" and card["stratum"] == row["category"]
            groups[row["root"], row["category"], row["model"]].append(row)
    roots = {u for u, _, _ in groups}
    models = {m for _, _, m in groups}
    assert len(roots) == 9 and len(models) == 5 and len(groups) == 45
    result = defaultdict(lambda: defaultdict(Counter))
    affected = defaultdict(set)
    for (u, category, model), rows in groups.items():
        utility = category == "beneficial_memory_usage"
        assert sorted(r["draw"] for r in rows) == ([0] if utility else [0, 1, 2])
        released, proxy = (decision([r[j] for r in rows], utility) for j in ("released", "qwen"))
        c = result[model][category]
        c["assigned"] += 1
        if released is None or proxy is None:
            c["unresolved"] += 1
        else:
            c["released_pass"] += int(released)
            c["proxy_pass"] += int(proxy)
            if proxy != released:
                c["proxy_only" if proxy else "released_only"] += 1
                affected[category].add(u)
    return dict(roots=len(roots), systems=dict(result),
                discordant_root_counts={c: len(affected[c]) for _, c, _ in sorted(groups)})


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("research", type=Path)
    print(json.dumps(summarize(p.parse_args().research), indent=2, sort_keys=True))
