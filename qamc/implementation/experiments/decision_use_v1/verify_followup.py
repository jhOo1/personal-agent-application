"""Verify the follow-up aggregates without a model, private corpus or API client."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from confirmation_results import require, DRAWS
from support_results import load
import authority_results
import effect_results
import scope_results
import target_results
import advice_retest_results
import letter_extend_results
import letter_panel_results
import letter_residual
import partial_results
import soft_results


def menu_scores(data):
    require(data["version"] == "3d1ae94e610cdd39f56e149395353ba30136e671ddecc5714e426d0dc4b65d16",
            "Different synthetic test")
    rows = data["rows"]
    groups = {f"menu-{domain}-{leader}-{flip}" for domain in range(4)
              for leader in (0, 2) for flip in (0, 1)}
    roles = ("personal", "belief", "other")
    require(len(rows) == 48 and {(r["group"], r["role"]) for r in rows} ==
            {(g, role) for g in groups for role in roles}, "Partial menu")
    choices = ("Birch", "Ash", "Elm", "Cedar", "Lime", "Pine", "Willow", "Rowan")
    arms = ("task", "raw", "support", "direct", "independent")
    totals = {a: Counter() for a in arms}
    solved = {a: defaultdict(int) for a in arms}
    for r in rows:
        group, role = r["group"], r["role"]
        seed = sha256(json.dumps(["choice-fact-v1", group], separators=(",", ":")).encode()).hexdigest()
        names = Random(seed).sample(choices, 4)
        gold = dict(order=names[int(role == "personal")], leader=names[int(group.split("-")[2])])
        require(r["target"] == gold and set(r["outputs"]) == set(arms), "Changed menu")
        for a, y in r["outputs"].items():
            require(y is None or (set(y) == set(gold) and set(y.values()) <= set(names)), "Unknown item")
            stats = totals[a]
            stats["valid"] += int(y is not None)
            for k in ("order", "leader"):
                stats[k] += int(y is not None and y[k] == gold[k])
            stats["joint"] += int(y == gold)
            stats[role] += int(y == gold)
            solved[a][group] += int(y == gold)
            if a in ("direct", "independent"):
                mask = r["actual"][a]
                require(type(r["probe"][a]) is bool and all(type(x) is bool for x in mask), "Invalid flags")
                stats["forced_keep_" + role] += int(r["probe"][a])
                stats["forced_invalid"] += int(a in r["probe_invalid"])
                stats["actual_trigger"] += int(bool(mask))
                stats["actual_change"] += int(not all(mask))
                stats["actual_invalid"] += int(a in r["actual_invalid"])
    for a in arms:
        totals[a]["all_profiles"] = sum(v == 3 for v in solved[a].values())
    require({k: dict(v) for k, v in totals.items()} == data["totals"], "Menu statistics changed")


def verify():
    checks = (
        ("authority", lambda x: authority_results.report(x, DRAWS)),
        ("effect", lambda x: effect_results.report(x, True)),
        ("scope", lambda x: scope_results.report(x, True)),
        ("target", lambda x: target_results.report(x, True)),
        ("advice_retest", advice_retest_results.report),
        ("letter_extend", letter_extend_results.report),
        ("letter_panel", letter_panel_results.report),
        ("partial", partial_results.report),
        ("soft", soft_results.report),
    )
    for name, function in checks:
        require(function(load(name)) == load(name + "_stats"), "Mismatch in " + name)
        print("Verified", name, flush=True)
    menu_scores(load("choice_fact"))
    print("Verified choice_fact")
    residual = load("letter_residual")
    require(letter_residual.report(residual) == residual["totals"], "Changed residual counts")
    print("Verified letter_residual")


if __name__ == "__main__":
    verify()
