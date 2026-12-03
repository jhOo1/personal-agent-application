"""Report known overlap independently of scoring; absence from a roster is not proof of non-exposure."""
from collections import Counter, defaultdict
from pathlib import Path
import json
from release_inputs import HERE, ROOT, iter_release_cards
from qamc.common import sha


def exposure_groups(cards):
    raw = ROOT / "runs" / HERE.parent.name / "unified_development_panel_v1/private/FROZEN.json"
    bank = json.loads(raw.read_bytes())["cards"]
    coordinate = json.loads((HERE.parent / "rpeval_formal_multi_coverage_v1/MANIFEST_300.json").read_bytes())
    rpe = {(x["source_file"],x["row_index"]):x["uid"] for x in coordinate}
    transfer = {(x["domain"],sha([x["task"],x["sources"]])):u for u,x in bank.items() if x["domain"]!="RPEval"}
    labels = {}
    group_types = defaultdict(set)
    for c in cards:
        uid = (rpe.get((c["source_file"],c["row_index"])) if c["domain"]=="RPEval"
               else transfer.get((c["domain"],sha([c["task"],c["sources"]]))))
        historical = bank.get(uid)
        if historical is not None:
            assert all(c[k] == historical[k] for k in ("task","sources","domain"))
            labels[c["uid"]] = historical["partition"]
            group_types[c["domain"],c["group"]].add(historical["partition"])
    assert Counter(labels.values()) == {"development":216,"phase_check":44}
    for c in cards:
        types = group_types[c["domain"],c["group"]]
        if c["uid"] not in labels:
            labels[c["uid"]] = "other_same_known_group" if types else "outside_260_history_unknown"
    return labels


if __name__ == "__main__":
    cards=list(iter_release_cards())
    labels=exposure_groups(cards)
    print(json.dumps({d:Counter(labels[c["uid"]] for c in cards if c["domain"]==d)
                      for d in sorted({c["domain"] for c in cards})},indent=2))
