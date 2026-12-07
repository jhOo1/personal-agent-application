"""Recreate the neutral reviewer packet and verify identities on unblinding."""
import json
import random
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

from settle import HERE, read


def review(repo, packet):
    root = repo / "runs" / HERE.parent.name
    study = root / HERE.name
    cards = read(root / "common_writer_composition_v1/private/FROZEN.json")["cards"]
    drafts = {}
    for record in sorted((study / "Writer/visible").glob("*/record.json")):
        receipt = read(record)
        assert receipt["status"] == "OK"
        unit = receipt["unit"]
        drafts.setdefault(unit["root_id"], {})[unit["method"]] = read(record.with_name("response.json"))["answer"]
    rng = random.Random(26207)
    votes = read(packet / "results.json")
    assert len(votes) == len(drafts) == len({v["case"] for v in votes}) == 8
    tally = Counter()
    for i, (uid, arms) in enumerate(sorted(drafts.items()), 1):
        order = sorted(arms)
        rng.shuffle(order)
        choice = next(v for v in votes if str(v["case"]) == str(i))
        card = cards[uid]
        assert card["partition"] == "development"
        expected = dict(task=card["task"],preferences=[s["text"] for s in card["sources"]],
                        A=arms[order[0]],B=arms[order[1]])
        assert read(packet / f"{i}.json") == expected
        for pos, name in zip("ab", order):
            assert choice[pos] in (0,1)
            tally[name+"_flagged"] += choice[pos]
        winner = {"A":order[0],"B":order[1],"tie":"tie"}[choice["winner"]]
        tally[winner+"_preferred"] += 1
    return dict(letters=len(drafts),outcomes=tally,
                ballot_sha256=sha256((packet/"results.json").read_bytes()).hexdigest())


if __name__=="__main__":
    print(json.dumps(review(*map(Path,sys.argv[1:])),indent=2))
