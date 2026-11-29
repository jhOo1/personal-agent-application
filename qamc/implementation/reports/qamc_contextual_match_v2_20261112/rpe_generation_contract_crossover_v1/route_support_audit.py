"""Inspect already recorded B consensus on the current no-history route."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path


def compare(panel, estimates):
    rank = {row["uid"]:row for row in estimates}
    assert len(panel) == len({row["uid"] for row in panel}) == 96
    counts = {}
    for rule in ("MLE_and_IPE_B", "fusion_and_IPE_B", "exactly_one_MLE_and_IPE_B"):
        out = Counter()
        for row in panel:
            if row["route"] != "empty":
                continue
            old = rank[row["uid"]]
            policies = old["policies"]
            first = "PAPER_FUSION" if rule == "fusion_and_IPE_B" else "MLE_ONLY"
            votes = list(zip(policies[first]["policy"],policies["IPE_ONLY"]["policy"]))
            assert len(votes) == len(old["author_labels"]) == row["positions"]
            keep = [i for i,vote in enumerate(votes) if vote == ("B","B")]
            if rule == "exactly_one_MLE_and_IPE_B" and len(keep) != 1:
                keep = []
            scope = row["stratum"]
            out[f"{scope}/allocated"] += 1
            if keep:
                out[f"{scope}/activated"] += 1
            for i in keep:
                out[f"selected/{old['author_labels'][i]}"] += 1
        counts[rule] = out
    return dict(rules=counts,model_requests=0,diagnostic_only=True)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("panel",type=Path)
    cli.add_argument("rank_archive",type=Path)
    args=cli.parse_args()
    def rows(path):
        return json.loads(path.read_text())["rows"]
    print(json.dumps(compare(rows(args.panel),rows(args.rank_archive)),indent=2,sort_keys=True))
