"""Select the next disjoint block under the existing RPEval sampling design."""
from itertools import combinations
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE.parent / "paired_switch_v1"
sys.path.insert(0, str(ORIGINAL))
import roster2 as roster


def sample(archive):
    previous = json.loads((ORIGINAL / "MANIFEST.json").read_bytes())
    draw_first = roster.draw

    def next_block(pool, formal, candidates):
        # Let NearIndex see the first block before making any new choices.
        with patch.object(roster, "N", 48):
            both = draw_first(pool, formal, candidates)
        keys = list(both)
        assert keys[:24] == previous["ids"]
        for i, sources in zip(keys, previous["sources"]):
            assert [j for t in roster.TYPES for j in both[i][t]] == sources
        return {i: both[i] for i in keys[24:]}

    with patch.object(roster, "draw", next_block):
        rows, manifest = roster.build(archive)
    assert not set(previous["ids"]).intersection(manifest["ids"])
    pool, formal = roster.load(archive)
    earlier = formal + [pool[i] for i in (*roster.SMOKE, *roster.PREVIOUS, *previous["ids"])]
    for a, b in combinations(rows[::2], 2):
        assert a["id"] != b["id"]
    for row in rows[::2]:
        q = roster.norm(row["question"])
        for old in earlier:
            ref = roster.norm(old["question"])
            assert not roster.near(q, ref) and not roster.near(ref, q)
    manifest["preceding_block"] = previous["digest"]
    return rows, manifest


if __name__ == "__main__":
    from argparse import ArgumentParser
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--register", action="store_true")
    args = parser.parse_args()
    rows, meta = sample(args.archive)
    target = HERE / "sample.json"
    if args.register:
        with target.open("x", encoding="utf8", newline="\n") as f:
            f.write(json.dumps(meta, indent=1) + "\n")
    assert json.loads(target.read_bytes()) == meta
    print("Question pairs:", len(rows) // 2, "digest:", meta["digest"])
