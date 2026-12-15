"""Which auxiliary comparisons depend on a quoted digit? Work entirely offline."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import json

from confirmation_results import require
from support_results import load
from veto_resume import study, canonical, validated


def native(cache, judge, card, text):
    request = study.b.wires.judge_wire(card, text)
    collected = []

    def parse(raw):
        return study.b.settle.checked_score(card["track"], study.b.wires.parse_rating(card, raw))

    def strict(raw):
        collected.append(raw)
        return parse(raw)

    phase = study.NAME + "-" + judge
    try:
        score = validated(cache, phase+"/grade", "PersistJudge", request, strict)
        return score, True
    except ValueError as exc:
        if str(exc) != "Invalid PersistJudge after 3 attempts":
            raise
    for raw in collected:
        try:
            return parse(canonical(raw)), False
        except (ValueError,KeyError,TypeError):
            continue
    raise ValueError("Missing score")


def audit(root, out, ledger):
    study.b.fill.bridges(root.resolve())
    trials, _ = study.old.prepare(root)
    cache = study.local_client(out)
    totals = {judge:Counter() for judge in study.JUDGES}
    affected = {judge:[] for judge in study.JUDGES}
    for key, case in trials.items():
        for wave, reader in (("old",cache), ("new",study.Fresh(cache))):
            texts, changed = study.deliveries(reader,key,case)
            tag = wave + "_" + key
            for judge in study.JUDGES:
                with patch.object(study.b.fill, "ACTIVE", judge):
                    for a,text in texts.items():
                        score, strict = native(cache,judge,case[2],text)
                        require(score == ledger["other"][judge][tag][a], "Changed native value")
                        totals[judge]["native" if strict else "quoted"] += 1
                        if not strict:
                            affected[judge].append(dict(position=tag, arm=a, switched=changed))
    for judge in study.JUDGES:
        require(sum(totals[judge].values()) == 156, "Incomplete regrade")
    return {j:dict(counts=dict(totals[j]), changed=sum(r["switched"] for r in affected[j]),
                   positions=sorted(affected[j], key=lambda r:(r["position"],r["arm"])))
            for j in study.JUDGES}


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    result = audit(args.root, args.out, load("veto"))
    if args.save:
        args.save.write_text(json.dumps(result, indent=1) + "\n", encoding="utf8", newline="\n")
    else:
        require(result == load("veto_formats"), "Format counts changed")
    print({j:(s["counts"], s["changed"]) for j,s in result.items()})
