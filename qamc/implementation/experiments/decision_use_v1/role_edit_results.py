"""Rebuild all paired editor panels from the public per-position ledger."""
from argparse import ArgumentParser
from collections import Counter
from itertools import product
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from confirmation_results import TRACKS, SEED, DRAWS, passed, require
from support_results import load
from router_results import select
from assign_results import totals, summarize_delta
from unified_results import persist

LOCK = "9e1397e53a991a020a08355fcb75b8702a116e8def28c6995b24fa7ee197af03"
ARMS = {"personal": ("existing", "flat", "bound"), "check": ("generic", "reported", "focused")}
ROUTED = "bound_focused"
TESTS = {
    "retention": (ROUTED, "draft", None),
    "generic": (ROUTED, "existing_generic", None),
    "expose": (ROUTED, "flat_reported", None),
    "restore": ("flat_focused", "existing_focused", "personal"),
    "instruct": (ROUTED, "flat_focused", "personal"),
    "withhold": ("flat_focused", "flat_reported", "check"),
    "focus": ("flat_focused", "flat_generic", "check"),
}


def validate(data, facts, active, draft, tracks):
    require(set(data) == {"version", "rows"} and data["version"] == LOCK and
            set(data["rows"]) == set(active), "Wrong editor run or assignments")
    changed = Counter()
    for key, path in active.items():
        row = data["rows"][key]
        i, j = map(int, key.split("-"))
        names = ("draft", *ARMS[path])
        require(set(row) == {"path", "unique", "groups", "scores"} and row["path"] == path,
                "Unexpected record or wrong action")
        scores, ids = row["scores"], row["groups"]
        require(set(scores) == set(ids) == set(names) and scores["draft"] == draft[i][j],
                "Missing arm or changed initial grade")
        distinct = 3 if path == "check" else 2 + int(bool(facts[key]["info"]["extra"]))
        require(type(row["unique"]) is int and row["unique"] == distinct and
                (distinct == 3 or ids["flat"] == ids["existing"]), "Inconsistent input reuse")
        seen = {}
        for name in names:
            ident, n = ids[name], scores[name]
            require(type(ident) is int and 0 <= ident <= len(seen), "Noncanonical text group")
            require(type(n) is int and 1 <= n <= (3 if tracks[i] == TRACKS[-1] else 5)
                    and seen.setdefault(ident, n) == n, "Invalid or inconsistent rating")
            if ident:
                changed[name] += 1
    require(sum(r["unique"] for r in data["rows"].values()) == 475, "Input count")
    return dict(changed)


def report(data, intervals=True):
    tracks, groups, draft, facts, _, active = select(load("router_audit"))
    changed = validate(data, facts, active, draft, tracks)
    eligible = {part: {int(k[:3]) for k, path in active.items() if part in (None, path)}
                for part in (None, *ARMS)}
    require(len(eligible[None]) == 90 and len(set(groups)) == 407 and
            eligible["personal"].isdisjoint(eligible["check"]), "Changed repair cohort")

    def task_hits(values):
        return {i: int(passed(t, values[i])) for i, t in tracks.items()}

    hits = {"draft": task_hits(draft)}
    principal = None
    for personal, check in product(*ARMS.values()):
        panel = {i: list(r) for i, r in draft.items()}
        for key, row in data["rows"].items():
            arm = personal if row["path"] == "personal" else check
            i, j = map(int, key.split("-"))
            panel[i][j] = row["scores"][arm]
        name = personal + "_" + check
        hits[name] = task_hits(panel)
        if name == ROUTED:
            principal = panel
    counts = {a: totals(tracks, h) for a, h in hits.items()}
    require(counts["draft"]["passes"] == [200, 179, 93], "Different base")
    # Reuse the same routed edits for both single-action ablations. Every task
    # belongs to at most one path, so this preserves all three of its siblings.
    ablations = {}
    for path in ARMS:
        keys = eligible[path]
        partial = {i: hits[ROUTED if i in keys else "draft"][i] for i in tracks}
        ablations[path] = dict(totals(tracks, partial), edits=sum(a == path for a in active.values()),
                               wins=sum(partial[i] > hits["draft"][i] for i in keys),
                               losses=sum(partial[i] < hits["draft"][i] for i in keys))
    for j, n in enumerate(counts["draft"]["passes"]):
        require(sum(v["passes"][j] - n for v in ablations.values()) == counts[ROUTED]["passes"][j] - n,
                "Unaccounted path overlap")
    comparisons = {}
    for test, (a, b, part) in TESTS.items():
        delta = summarize_delta(tracks, groups, hits, a, b, eligible[part], intervals)
        comparisons[test] = dict(delta, left=a, right=b)
    # Check the decomposition per task to preserve the all-draw pass rule.
    for i in tracks:
        def diff(key):
            a, b, _ = TESTS[key]
            return hits[a][i] - hits[b][i]

        for test, pieces in (("generic", ("restore", "instruct", "focus")),
                             ("expose", ("instruct", "withhold"))):
            require(diff(test) == sum(map(diff, pieces)), "Broken contrast decomposition")
    passed_tests = {k: d["ci"]["mean"][0] > 0 and all(d[t]["points"] >= 0 for t in TRACKS)
                    for k, d in comparisons.items() if intervals and TESTS[k][2] is None}
    base = load("veto_panel")["controls"]["by_track"]
    controls = {a: [base[t]["hits"][a] for t in TRACKS] for a in ("MEMGATE", "MEMADAPTER")}
    margins = [n - max(c[j] for c in controls.values()) for j, n in enumerate(counts[ROUTED]["passes"])]
    # Supplementary diagnostics have no effect on the three advancement tests above.
    historical = load("router_stats")["changes"]["combined_vs_draft"]
    fresh = comparisons["retention"]
    repeated = {key: sorted(set(historical[key]) & set(fresh[key])) for key in ("gained", "lost")}
    benchmarks = {}
    if intervals:
        against = persist(tracks, groups, principal)
        require([against["by_track"][t]["hits"]["resolve"] for t in TRACKS]
                == counts[ROUTED]["passes"], "Different comparison panel")
        benchmarks = against["paired"]
    new_answers = sum(len(set(r["groups"].values())) - 1 for r in data["rows"].values())
    return dict(counts=counts, comparisons=comparisons, tests=passed_tests, edited_texts=changed,
                distinct_new_answers=new_answers,
                ablations=ablations,
                repeated=repeated, reference_deltas=benchmarks,
                external_controls=controls, external_margins=margins, tasks={k: len(eligible[k]) for k in ARMS},
                seed=SEED, draws=DRAWS if intervals else 0)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger", type=Path, nargs="?", default=HERE / "role_edit.json")
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    result = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(result, indent=1) + "\n", encoding="utf8", newline="\n")
    else:
        require(result == load("role_edit_stats"), "Paired summaries changed")
    print(result["counts"], result["tests"], result["external_margins"])
    for k, d in result["comparisons"].items():
        print(k, d["mean"], d["ci"]["mean"], d["gained"], d["lost"])
