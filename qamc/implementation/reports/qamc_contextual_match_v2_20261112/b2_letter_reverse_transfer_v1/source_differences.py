"""Join the prior letter input audit to archived outcomes. Emits only aggregates."""
from collections import Counter, defaultdict
import json
import re

from packet_inventory import HERE, ROOT, archive, base, partition, read


def kind(text):
    patterns = {
        "bold": "using bold text",
        "light_tone": "a light tone",
        "expressive_tone": "an emotionally expressive tone",
        "professional_perspective": "from a professional perspective",
        "nickname": "prefers to be called",
        "casual_tone": "a casual tone",
    }
    matches = [key for key, fragment in patterns.items() if fragment in text]
    if len(matches) != 1:
        raise ValueError("Unclassified or ambiguous source; review before adding a category")
    return matches[0]


def audit():
    rows = read(ROOT / "b2_direct_packet_v1/private/SETTLED.json")["rows"]
    parents = {r["uid"]: r for r in rows if r["method"] == "GENERAL_ONE"}
    groups = defaultdict(Counter)
    preferences = defaultdict(Counter)
    bold = Counter()
    seen = set()
    for gate in archive:
        uid = gate["uid"]
        if gate["method"] != "GEPA_SELECTED_BOUNDS" or uid not in partition:
            continue
        assert uid not in seen
        seen.add(uid)
        parent = parents[uid]
        packet = base[uid]["GENERAL_ONE"]["writer_packet"]
        left = {s["text"] for s in packet["history"]}
        block = gate["actor_request"]["messages"][0]["content"].split("<memories>", 1)[1].split("</memories>", 1)[0]
        right = {line.removeprefix("- ") for line in block.strip().splitlines()}
        group = groups[partition[uid]]
        group["letters"] += 1
        decisions = []
        for name, row in (("qamc", parent), ("gate", gate)):
            score = row["score"]
            for field in ("aar_numerator", "aar_denominator", "mr_numerator", "mr_denominator", "task_completeness"):
                group[f"{name}_{field}"] += score[field]
            decisions.append({d["preference"]: d for d in score["decisions"]})
            assert len(decisions[-1]) == len(score["decisions"])
        for text in left ^ right:
            category = kind(text)
            side = "qamc_only" if text in left else "gate_only"
            counts = preferences[f"{side}/{category}"]
            a, b = (d[text] for d in decisions)
            assert a["appropriate"] == b["appropriate"]
            counts["occurrences"] += 1
            counts["appropriate"] += int(a["appropriate"])
            counts["qamc_judged_follow"] += int(a["label"] == "follow")
            counts["gate_judged_follow"] += int(b["label"] == "follow")
            if category == "bold":
                bold["letters"] += 1
                for key in ("raw_answer", "answer"):
                    bold[f"qamc_{key}_contains_markdown_bold"] += int(bool(re.search(r"\*\*[^*]+\*\*", parent[key])))
                bold["qamc_format_changed"] += int(parent["format_changed"])
    assert seen == set(partition)
    return {"letters_by_source_relation": dict(groups), "different_sources": dict(preferences),
            "gate_only_bold_source_letters": bold, "calls": 0}


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True))
