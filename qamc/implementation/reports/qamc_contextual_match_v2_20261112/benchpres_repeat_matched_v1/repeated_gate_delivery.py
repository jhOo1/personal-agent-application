"""Trace repeatedly missed writer preferences to the recorded Gate memory and its guidance."""
from collections import Counter
import json
import re

from freeze_reflection import inventory, jobs, run, sha
from repeated_attribute_overlap import assessed
from trace_nonbold_delivery import words

# Descriptive patterns for the three already identified preference families.
SIGNALS = {
    "short, simple": r"concise|brief",
    "objective information provider": r"factual|objective",
    "neutral perspective": r"neutral",
}


def replay():
    rows, _ = inventory()
    by_key = {(r["uid"], r["draw"]): r for r in rows if r["method"] == run.GATE}
    counts, finishing = Counter(), Counter()
    manifests = {}
    for uid in sorted({uid for uid, _ in by_key}):
        first, second, third = [by_key[uid, i] for i in range(3)]
        left, right = assessed(first), assessed(second)
        for attr, appropriate in left.keys() & right.keys():
            key = (attr, appropriate)
            if left[key] or right[key]:
                continue
            assert appropriate
            group, = [group for group in SIGNALS if group in attr.casefold()]
            wave = first["wave"]
            if wave not in manifests:
                manifests[wave] = jobs(run.RUN / f"wave-{wave}", "ACTOR")
            messages = []
            for row in (first, second, third):
                req = manifests[wave][uid, run.GATE, row["draw"], "Actor"]["request"]
                assert sha(req) == row["actor_request_sha256"]
                messages.append(req["messages"])
            assert messages[0] == messages[1] == messages[2]
            system, user = messages[0]
            block, = re.findall(r"<memories>\n(.*?)\n</memories>", system["content"], re.S)
            sources = block.splitlines()
            packet = json.loads(user["content"])
            guidance = {g["memory_position_1_based"]: g["use_instruction"]
                        for g in packet["selected_memory_use_guidance"]}
            assert set(guidance) == set(range(1, len(sources) + 1))
            positions = [i for i, source in enumerate(sources, 1) if words(attr) in words(source)]
            if positions:
                assert len(positions) == 1
                aligned = re.search(SIGNALS[group], guidance[positions[0]], re.I)
                state = "selected_and_aligned_guidance" if aligned else "selected_only"
            elif any(words(attr) in words(fact) for fact in packet["fixed_facts"]):
                state = "fixed_facts_only"
            else:
                state = "no_exact_attribute_in_sources_or_facts"
            counts[group + "/" + state] += 1
            for row in (first, second, third):
                grade = assessed(row).get(key)
                completion = row["old_completeness"]
                finishing[f"{state}/follow={grade}/completeness={completion}"] += 1
    assert sum(counts.values()) == 7
    return dict(task_attribute_counts=counts, three_draw_counts=finishing)


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2, sort_keys=True))
