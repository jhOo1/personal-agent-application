"""Join the original intent labels only after all three independent ratings are locked."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import sys
import json

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from confirmation_results import require
from support_results import load
from profile_roles import extract, ROLE_HASH
import unified_grading_results as ratings


def direction(pair):
    return pair["candidate"]["Macro"] - pair["v41"]["Macro"]


def inspect(archive=None):
    rows, base, routes = ratings.recover()
    grades = {ratings.SOURCE: base, **load("unified_grading")["judges"]}
    questions = {r["label"]: r["question"] for r in rows}
    order = load("priority")
    specialists = {k for k in routes if routes[k] == "specialist"}
    require(all(order[k]["order"] == "BCA" for k in specialists), "Different intervention")
    roles = extract(archive) if archive is not None else None
    result = {}
    for name in ("general", "specialist", "both"):
        keys = [k for k in routes if name == "both" or name == routes[k]]
        one = {}
        for label, d in (("wins", 1), ("losses", -1)):
            agreed = [k for k in keys if all(direction(g[k]) == d for g in grades.values())]
            axis = dict(Counter(k.split("-")[0] for k in agreed))
            one[label] = dict(n=len(agreed), questions=len({questions[k] for k in agreed}), split=axis)
            if roles is not None:
                one[label]["roles"] = dict(Counter(roles.get(k, "multi") for k in agreed))
        if roles is not None:
            one["counts"] = dict(Counter(roles.get(k, "multi") for k in keys))
            one["net"] = {m: {g: sum(direction(v[k]) for k in keys if roles.get(k, "multi") == g)
                              for g in sorted(one["counts"])} for m, v in grades.items()}
        result[name] = one
    return dict(role_hash=ROLE_HASH, consensus=result)


def verify(data):
    """Verify public totals independently. The role join itself needs the source archive."""
    visible = inspect()
    require(data["role_hash"] == ROLE_HASH, "Different labels")
    ref = load("unified_grading_stats")
    for branch, values in visible["consensus"].items():
        row = data["consensus"][branch]
        for outcome in ("wins", "losses"):
            detail = row[outcome]
            require({k: v for k, v in detail.items() if k != "roles"} == values[outcome]
                    and sum(detail["roles"].values()) == ref["consensus"][branch][outcome],
                    "Unexpected consensus")
            require(all(0 <= n <= row["counts"][k] for k, n in detail["roles"].items()), "Role margin")
        for name, summary in ref["judges"].items():
            target = summary["changed"] if branch == "both" else summary["by_route"][branch]
            require(sum(row["net"][name].values()) == target["net"] and
                    sum(row["counts"].values()) == target["n"], "Inconsistent grade counts")
    all_rows = data["consensus"]
    for field in ("wins", "losses"):
        sum_roles = Counter(all_rows["general"][field]["roles"]) + Counter(all_rows["specialist"][field]["roles"])
        require(sum_roles == all_rows["both"][field]["roles"], "Role totals disagree")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--archive", type=Path)
    p.add_argument("--save", type=Path)
    p.add_argument("--check", type=Path)
    args = p.parse_args()
    if args.archive:
        observed = inspect(args.archive)
        verify(observed)
        if args.save:
            args.save.write_text(json.dumps(observed, indent=2) + "\n", encoding="utf-8")
        if args.check:
            require(observed == json.loads(args.check.read_bytes()), "Role join changed")
    else:
        require(args.check is not None and args.save is None, "Supply the source archive to rebuild")
        observed = json.loads(args.check.read_bytes())
        verify(observed)
    print(observed["consensus"]["specialist"])
