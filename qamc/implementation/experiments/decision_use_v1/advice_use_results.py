"""Distinguish the reader's top choice, the action it triggers and final-answer correctness."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path
from random import Random
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import comparators as controls
import intent_results as extra
import profile_roles as labels
import unified_grading_results as grades
from confirmation_results import DRAWS, SEED, quantiles, require
from support_results import load

ROLES = dict(zip("ABC", labels.ROLES))
SECOND = ("BCA", "BAC")


def paired(pairs):
    pairs = list(pairs)
    require(all(a in (0, 1) and b in (0, 1) for a, b in pairs), "Expected answer scores")
    changes = Counter(b-a for a, b in pairs)
    return dict(n=len(pairs), before=sum(a for a, _ in pairs), after=sum(b for _, b in pairs),
                gains=changes[1], losses=changes[-1])


def grouped(pairs, reference):
    require(set(pairs) <= set(reference), "Missing reference roles")
    return {g: paired(pair for k, pair in pairs.items() if reference[k] == g) for g in labels.ROLES}


def first_choice(orders, roles):
    """No ranking means that the reader did not return a vote on this path."""
    require(set(orders) == set(roles), "Mismatched reader roster")
    confusion = {g: Counter() for g in labels.ROLES}
    for key, order in orders.items():
        if order is not None:
            require(sorted(order) == list(ROLES), "Bad order")
            confusion[roles[key]][ROLES[order[0]]] += 1
    totals = {g: dict(c) for g,c in confusion.items()}
    return dict(available=sum(map(bool, orders.values())), missing=list(orders.values()).count(None),
                top_correct=sum(c[g] for g,c in confusion.items()), truth_by_top=totals)


def question_contrast(rows):
    """Difference in the return to reading within the same question, given the same top vote."""
    groups = defaultdict(lambda: defaultdict(list))
    for r in rows:
        if extra.policy.should_read(r["action"], r["order"], 1, "first"):
            scores = r["scores"]
            groups[r["question"]][r["order"]].append((scores["v41"]["Macro"],scores["first"]["Macro"]))
    mixed = [v for _,v in sorted(groups.items()) if set(v) == set(SECOND)]
    require(mixed, "No question with both orders")
    def mean(pairs):
        return sum(b-a for a,b in pairs) / len(pairs)
    gap = [mean(v["BCA"])-mean(v["BAC"]) for v in mixed]
    rng = Random(SEED)
    ci = quantiles([100*sum(rng.choices(gap, k=len(gap)))/len(gap) for _ in range(DRAWS)])
    return dict(questions=len(mixed), order={o: paired(p for v in mixed for p in v[o]) for o in SECOND},
                question_weighted_gap_pp=round(100*sum(gap)/len(gap),2), ci=ci, seed=SEED, draws=DRAWS)


def response_report():
    rows, changes, routes = grades.recover()
    votes = load("priority")
    pairs = {}
    for r in rows:
        if r["positions"] != 1:
            continue
        k = r["label"]
        before = r["scores"]["v41"]["Macro"]
        after = changes[k]["candidate"]["Macro"] if k in changes else before
        if routes.get(k) == "specialist":
            require(votes[k]["order"] == "BCA", "Unexpected reread")
        pairs[k] = before, after
    require(len(pairs) == len(votes) == 300 and set(pairs) == set(votes), "Incomplete singles")
    by_order = {o: paired(p for k,p in pairs.items() if votes[k]["order"] == o) for o in SECOND}
    aux = extra.prepare(load("intent"), load("intent_meta"))
    check = {o: paired((r["scores"]["v41"]["Macro"],r["scores"]["first"]["Macro"])
                        for r in aux if r["order"] == o and
                        extra.policy.should_read(r["action"],o,1,"first")) for o in SECOND}
    info = dict(single=paired(pairs.values()), deployed=by_order, auxiliary_reopen=check,
                within_question=question_contrast(aux))
    return info, pairs


def report(archive):
    info, pairs = response_report()
    gold = labels.extract(archive)
    votes = {k: v["order"] for k, v in load("priority").items()}
    joined = {scope: grouped({k: p for k,p in pairs.items() if k.startswith(scope)}, gold)
              for scope in ("implicit", "explicit")}
    joined["single"] = grouped(pairs, gold)
    net = load("unified_roles")["consensus"]["both"]["net"][grades.SOURCE]
    require(all(v["after"]-v["before"] == net[g] for g,v in joined["single"].items()),
            "Disagreement with three-grader summary")
    # Only the explicit single split has question keys for this external comparison.
    source = controls.source("des2gen_split")["rerun"]["explicit_preference/single"]
    require([idx for idx,n,m,a in source if n == 1 and m == a] == list(range(150)), "Bad split")
    ext = {f"explicit-single-{i:03d}": a for i,_,_,a in source}
    joined["des2gen_to_qamc_explicit"] = grouped({k:(v,pairs[k][1]) for k,v in ext.items()}, gold)
    return dict(response=info, reference_hash=labels.ROLE_HASH, reader=first_choice(votes, gold),
                response_by_reference=joined)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path, help="Original RPEval archive used only for the label join")
    target = p.add_mutually_exclusive_group(required=True)
    target.add_argument("--save", type=Path)
    target.add_argument("--check", type=Path)
    args = p.parse_args()
    data = report(args.archive)
    if args.save:
        args.save.write_text(json.dumps(data, indent=2)+"\n", encoding="utf-8")
    else:
        require(data == json.loads(args.check.read_bytes()), "Advice results changed")
    print(data["response"])
