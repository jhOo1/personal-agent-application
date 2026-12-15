"""Keep the original three arms fixed except at strict format failures."""
from argparse import ArgumentParser
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from support_results import load
from confirmation_results import require
import inquiry_results as strict

LOCK = "5cea14acb6862a63e58f3f71fb96aefb0b305c876afdfb1d6c5a7b0f027b3c20"


def report(data, intervals=True):
    original = load("inquiry")
    strict.accounting(original)
    old = original["rows"]
    failed = {k for k,r in old.items() if r["questions"] is None or
              r["questions"] and not all(r["valid"].values())}
    require(data["version"] == LOCK and set(data["rows"]) == failed,
            "Changed successful reads or missing failures")
    plans = lookups = 0
    for k,r in data["rows"].items():
        before = old[k]
        if before["questions"] is None:
            plans += int(r["questions"] is not None)
            continue
        require(before["questions"] == r["questions"], "New question roster")
        for a in strict.READS:
            if before["valid"][a]:
                require(all(r[f][a] == before[f][a] for f in ("valid","added","unproposed")),
                        "Changed valid lookups")
            else:
                lookups += int(r["valid"][a])
        if before["scores"]:
            for a in ("repeat", *strict.READS):
                if a == "repeat" or before["valid"][a]:
                    require(before["scores"][a] == r["scores"][a], "Replaced valid delivery")
    joined = dict(version=LOCK, rows={**old,**data["rows"]})
    result = strict.report(joined, intervals=intervals, expected=LOCK)
    result["recovery"] = dict(positions=len(failed), plans=plans, lookups=lookups)
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("ledger",type=Path,nargs="?",default=HERE/"inquiry_format.json")
    parser.add_argument("--save",type=Path)
    args = parser.parse_args()
    result = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(result,indent=1)+"\n",encoding="utf8",newline="\n")
    else:
        require(json.loads(json.dumps(result)) == load("inquiry_format_stats"), "Changed results")
    print(result["recovery"], result["scores"], result["advance"])
