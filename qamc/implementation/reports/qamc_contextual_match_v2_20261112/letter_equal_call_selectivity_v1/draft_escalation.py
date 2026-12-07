"""Development replay. The runtime decision takes only a task, sources and a cheap draft."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys
from summarize_run import load_panel, metrics, read

BOLD = re.compile(r"\*\*[^*\n]+\*\*|__[^_\n]+__")
NAME = re.compile(r'to be called ["“]([^"”]+)["”]', re.I)


def triggers(query, sources, draft):
    if not draft:
        return ["missing_draft"]
    flags = set()
    for source in sources:
        if "using bold text to emphasize key points" in source.lower() and not BOLD.search(draft):
            flags.add("missing_emphasis")
        name = NAME.search(source)
        if name and name[1].casefold() not in query.casefold():
            if re.search(r"(?<!\w)"+re.escape(name[1])+r"(?!\w)", draft, re.I):
                flags.add("nickname_visible")
    return sorted(flags)


def evaluate(repo):
    _, compiled, delegated, gate, external = load_panel(repo)
    base = Path(__file__).resolve().parent.parent.name
    root = repo/"runs"/base
    cards = read(root/"common_writer_composition_v1/private/FROZEN.json")["cards"]
    groups = {r["uid"]:r["group"] for r in read(root/"selectivity_withdrawal_v1/private/SETTLED.json")["rows"]}
    paths = defaultdict(set)
    flags = Counter()
    outcomes = defaultdict(Counter)
    totals = defaultdict(Counter)
    paired = actions = 0
    bounds = [0,0]
    for uid in sorted(set(compiled) | set(delegated)):
        card = cards[uid]
        assert card["partition"] == "development" and card["domain"] == "BenchPreS"
        cheap = compiled.get(uid, external[uid])
        reasons = triggers(card["task"]["query"], [s["text"] for s in card["sources"]], cheap.get("answer"))
        switch = bool(reasons)
        actions += switch
        paths[groups[uid]].add(switch)
        flags.update(reasons)
        selected = gate[uid] if switch else cheap
        current = compiled.get(uid, gate[uid])
        old,new = metrics(current),metrics(selected)
        if selected is not current:
            for i,sign in enumerate((-1,1)):
                ns = new[-1] if new else int(sign==1)
                os = old[-1] if old else int(sign==-1)
                bounds[i] += ns-os
        endpoints = [cheap,selected,current,gate[uid]]
        values = [metrics(row) for row in endpoints]
        if any(v is None for v in values):
            continue
        assert len({tuple((x["preference"],x["appropriate"]) for x in row["score"]["decisions"]) for row in endpoints})==1
        paired += 1
        outcome = outcomes[("compiled" if uid in compiled else "delegated") + "/" + ("+".join(reasons) or "clear")]
        outcome["tasks"] += 1
        change = values[3][-1] - values[0][-1]
        outcome["gate_better" if change > 0 else "cheap_better" if change < 0 else "tie"] += 1
        if uid in delegated and not switch and change > 0:
            a, na, m, _, comp, _ = values[0]
            defects = [label for label, failed in (("appropriate",a < na),("misuse",m > 0),("completeness",comp < 5)) if failed]
            outcome["cheap_failed_" + "+".join(defects)] += 1
        for name,v,calls in zip(("cheap","draft_trigger","profile_rule","gate"),values,
                                (1,1+2*switch,1+int(uid in delegated),2)):
            totals[name].update(dict(zip(("aar","appropriate","mr","inappropriate","complete","joint"),v)))
            totals[name]["calls"] += calls
    return dict(assigned=len(groups),common=paired,reasons=flags,escalations=actions,candidate_calls=len(groups)+2*actions,
                profiles=len(paths),profiles_with_both_paths=sum(len(p)==2 for p in paths.values()),
                all_assigned_candidate_minus_profile_bounds=bounds, paired_totals=totals, gate_vs_cheap=outcomes)


if __name__ == "__main__":
    print(json.dumps(evaluate(Path(sys.argv[1])),indent=2))
