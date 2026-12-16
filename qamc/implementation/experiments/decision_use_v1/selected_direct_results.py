"""Score the specified decision rule on the complete panels, retaining all other answers."""
from argparse import ArgumentParser
import json
from pathlib import Path

from advice_retest_results import paired
from confirmation_results import require
from selected_direct import panels, fill


def summary(rows):
    totals = {}
    for name in ("current", "support"):
        totals["direct" if name == "support" else name] = {
            f:sum(r["scores"][name][f] for r in rows) for f in ("Macro", "Micro", "UPB", "Judge")}
    return dict(n=len(rows), positions=sum(r["positions"] for r in rows), **totals)


def evaluate(data):
    require(data["version"] == "2fdc75a83cc4b00a6f973451ac43a5a6bfeb9a11fb1d58436ff2d5e8a899616d"
            and data["roster"] == "3e3a79dae4c405120f10d35ed0abd6ee9b348f4f9fc6a03e437352f86af88938",
            "Unmatched run")
    results = dict(ledger=fill.sha(data))
    groups = panels()
    require(set(data["rows"]) == {k for g in groups.values() for k,r in g.items() if r["eligible"]},
            "Incomplete or unexpected assignment")
    for panel, group in groups.items():
        rows = []
        for k, ref in group.items():
            x = ref["anchor"]
            y = data["rows"][k]["grade"] if ref["eligible"] else x
            rows.append(dict(label=k, question=ref["question"], positions=ref["positions"],
                             scores=dict(current=x,support=y), linked=ref["linked"], eligible=ref["eligible"]))
        selected = [r for r in rows if r["eligible"]]
        report = dict(**summary(rows),paired=paired(rows,"current"),
                      selected=summary(selected),
                      verified=summary([r for r in selected if r["linked"]]),
                      unverified=summary([r for r in selected if not r["linked"]]))
        if panel == "release":
            for prefix in ("explicit-single", "implicit-single"):
                report[prefix] = summary([r for r in rows if r["label"].startswith(prefix)])
        results[panel] = report
    def change(r, key):
        return r["direct"][key] - r["current"][key]
    full = [results[panel] for panel in groups]
    results["advance"] = (all(change(r,"Macro") >= 0 and change(r,"Judge") <= 0 and change(r,"UPB") <= 0
                              for r in full)
                          and any(change(r,"Macro") > 0 for r in full)
                          and change(results["release"]["explicit-single"],"Macro") >= 0)
    return results


if __name__=="__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger", type=Path)
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    result = evaluate(json.loads(args.ledger.read_bytes()))
    if args.save:
        fill.save(args.save, result)
    print(json.dumps(result,indent=2))
