"""Use the original matched receipt join; only numerical results leave the replay."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from author_match_replay import replay
from writer_agreement import choose

if __name__ == "__main__":
    arms = ("native", "rp")
    original, full = "deployed_exposure", "full"
    counts = defaultdict(Counter)
    effects = defaultdict(lambda: defaultdict(Counter))

    def observe(task, drafts, entry):
        query, memory = task["query"], task["memories"][0]["text"]
        swapped = {(w, m): drafts[w, full if m == original else original]
                   for w, m in drafts}
        chosen = choose(query, memory, drafts)
        opposite = choose(query, memory, swapped)
        for role in (entry["role"], "all"):
            counts[role]["tasks"] += 1
            counts[role]["higher_agreement_full"] += chosen == full
            counts[role]["exact_ties"] += chosen == opposite == original
            for w in arms:
                score = lambda mode: entry["match"][w+"_"+mode]
                for label, mode in (("deployed",original), ("full",full),
                                    ("agreement",chosen), ("opposite",opposite)):
                    effects[role][w][label] += score(mode)
    replay(Path(sys.argv[1]), export_families=True, observe=observe)
    print(json.dumps(dict(counts=counts, match=effects), indent=2))
