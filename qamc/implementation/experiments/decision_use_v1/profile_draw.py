"""Additional single-record profiles on the fixed 361 questions, without score access."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

import need_holdout as prev
from paired_jobs import b
from confirmation_results import require

sampler = prev.sampler
src = sampler.roster
NAME = "profile-draw-1"
LIMIT = 4


def rank(*parts):
    return src.digest([NAME, *parts])


def draw(archive):
    pool, formal = src.load(archive)
    require(src.digest([pool, formal]) == src.SOURCE_DIGEST, "Different construction pool")
    original = prev.roster(archive)
    require(sampler.rank(original) == "8f4d284f515506f1daebd1c676b182677a993682776147edc29e92dda75cd27b",
            "Changed 361-question roster")
    used = {src.norm(t) for r in formal for t in src.public(r)}
    used.update(src.norm(t) for i in sampler.prior_ids(archive) for t in src.records(pool[i]))
    used.update(src.norm(t) for _, _, _, t in original.values())
    other, _ = prev.paired_tastes.prepare(archive)
    probes = list(prev.common_sample.sample(archive).values()) + [r for pair in other.values() for r in pair]
    used.update(src.norm(m["text"]) for _, items, _ in probes for m in items)
    index = src.NearIndex(used)
    result = {}
    for parent in sorted(original, key=lambda k: rank("question", k)):
        group, _, question, old = original[parent]
        matches = [r for r in pool if r["question"] == question and old in src.records(r)]
        require(len(matches) == 1, "Ambiguous question")
        source = matches[0]
        n = 0
        for text in sorted(set(src.records(source)), key=lambda t: rank("history", parent, t)):
            norm = src.norm(text)
            if not norm or sampler.withdraw(question, [text], True) or index.matches(norm):
                continue
            roles = [role for role in src.TYPES for t in source[role] if t == text]
            if len(roles) != 1:
                continue
            k = rank("case", parent, text)[:16]
            require(k not in result and parent != k and text != old, "Reused position")
            result[k] = [group, roles[0], question, text, parent]
            index.add(norm)
            n += 1
            if n == LIMIT:
                break
    return dict(sorted(result.items()))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    cases = draw(args.archive)
    groups = Counter(v[0] for v in cases.values())
    print(len(cases), rank(cases), len(groups), Counter(groups.values()))
    if args.destination.resolve().is_relative_to(Path(__file__).resolve().parents[4]):
        raise ValueError("Keep private text outside the repository")
    b.fill.save(args.destination, cases)
