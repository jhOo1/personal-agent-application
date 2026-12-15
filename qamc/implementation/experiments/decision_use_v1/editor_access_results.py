"""Reconstruct editorial panels using only shared public scores, then test the frozen contrasts."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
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
from local_scope_results import joint_bootstrap
import role_edit_results as prior

LOCK = "136d85bc9906046b34db0159c3bfdc02cc822049725e7a6079d6e6b40219fb84"
ARMS = {"personal": ("existing", "flat", "bound"),
        "check": ("generic", "visible", "focused", "reported")}
FIXED = "flat_generic"
ROUTED = "bound_focused"
TESTS = {
    "retention": (FIXED, "draft", None),
    "restore": (FIXED, "existing_generic", "personal"),
    "withhold": (FIXED, "flat_visible", "check"),
    "withhold_focused": ("flat_focused", "flat_reported", "check"),
    "focus_hidden": ("flat_focused", FIXED, "check"),
    "focus_visible": ("flat_reported", "flat_visible", "check"),
    "passages": ("bound_generic", FIXED, "personal"),
    "simplify": (FIXED, ROUTED, None),
    "personal_only": ("personal_only", "draft", "personal"),
    "check_only": ("check_only", "draft", "check"),
}


def validate(data, facts, active, draft, tracks):
    require(set(data) == {"version", "rows"} and data["version"] == LOCK
            and set(data["rows"]) == set(active), "Incomplete or wrong run")
    distinct = 0
    for key, path in active.items():
        i, j = map(int, key.split("-"))
        row = data["rows"][key]
        arms = ("draft", *ARMS[path])
        require(set(row) == {"path", "unique", "scores", "groups"} and row["path"] == path,
                "Unexpected editor record")
        scores, ids = row["scores"], row["groups"]
        require(set(scores) == set(ids) == set(arms) and scores["draft"] == draft[i][j],
                "Wrong condition or draft")
        count = 4 if path == "check" else 2 + int(bool(facts[key]["info"]["extra"]))
        require(type(row["unique"]) is int and row["unique"] == count and
                (count != 2 or ids["existing"] == ids["flat"]), "Changed input reuse")
        seen = {}
        for a in arms:
            ident, grade = ids[a], scores[a]
            require(type(ident) is int and 0 <= ident <= len(seen), "Noncanonical text group")
            require(type(grade) is int and 1 <= grade <= (3 if tracks[i] == TRACKS[-1] else 5)
                    and seen.setdefault(ident, grade) == grade, "Inconsistent grade")
        distinct += len(seen) - 1
    require(sum(r["unique"] for r in data["rows"].values()) == 608, "Unexpected editor count")
    return distinct


def flip(tracks, groups, delta):
    """Two-sided conditional sign test with the full contrast as the statistic.

    Multiply the equal-weight percentage-point difference by 6. Each history
    changes sign as a unit, even when several tasks span multiple tracks.
    """
    net = Counter()
    for i, t in tracks.items():
        net[groups[i]] += delta[i] * (2 if t == TRACKS[-1] else 1)
    weights = [abs(v) for v in net.values() if v]
    counts = {0: 1}
    for weight in weights:
        new = Counter()
        for x, n in counts.items():
            new[x + weight] += n
            new[x - weight] += n
        counts = new
    observed = abs(sum(net.values()))
    tail = sum(n for x, n in counts.items() if abs(x) >= observed)
    return dict(net_histories=len(weights), max_weight=max(weights, default=0),
                p_two_sided=tail / (1 << len(weights)))


def draws(data, draft, personal, check):
    panel = {i: list(s) for i, s in draft.items()}
    for k, r in data["rows"].items():
        arm = personal if r["path"] == "personal" else check
        i, j = map(int, k.split("-"))
        panel[i][j] = r["scores"][arm]
    return panel


def wins(t, panel):
    return {i: int(passed(track, panel[i])) for i, track in t.items()}


def difference(hits, name):
    a, b, _ = TESTS[name]
    return {i: hits[a][i] - hits[b][i] for i in hits[a]}


def interaction(t, g, diffs, intervals):
    # The same task may have several changed siblings. Compare the final
    # pass indicators twice, then bootstrap the entire difference of differences.
    inter = {i: diffs["withhold_focused"][i] - diffs["withhold"][i] for i in t}
    require(all(inter[i] == diffs["focus_hidden"][i] - diffs["focus_visible"][i] for i in t),
            "Factorial identity")
    grouped = {tr: defaultdict(list) for tr in TRACKS}
    for i, track in t.items():
        grouped[track][g[i]].append(inter[i])
    result = dict(net=[sum(inter[i] for i in t if t[i] == tr) for tr in TRACKS],
                  by_task={str(i): d for i, d in inter.items() if d}, flip=flip(t, g, inter))
    cd, syc, bu = result["net"]
    result["mean"] = round((cd + syc + 2 * bu) / 6, 4)
    if intervals:
        result["ci"] = joint_bootstrap(grouped, DRAWS)
    return result


def repeat(t, g, draft, facts, active, hits):
    earlier = load("role_edit")
    prior.validate(earlier, facts, active, draft, t)
    before = wins(t, draws(earlier, draft, "flat", "generic"))
    require(totals(t, before)["passes"] == [200, 188, 98], "Different initial comparison")
    pairs = Counter()
    for i in t:
        a, b = before[i] - hits["draft"][i], hits[FIXED][i] - hits["draft"][i]
        pairs[a, b] += 1
    return dict(previous=totals(t, before), delta_pp=round(totals(t, hits[FIXED])["mean"] -
                totals(t, before)["mean"], 4), matrix={f"{a},{b}": n for (a,b),n in sorted(pairs.items())},
                repeated_wins=pairs[1, 1], repeated_losses=pairs[-1, -1],
                repeated_gain_histories=len({g[i] for i in t if before[i] == hits[FIXED][i] > hits["draft"][i]}))


def report(data, intervals=True):
    t, g, draft, facts, _, active = select(load("router_audit"))
    distinct = validate(data, facts, active, draft, t)
    eligible = {p: {int(k[:3]) for k, path in active.items() if p in (path, None)} for p in (None, *ARMS)}
    require(len(eligible[None]) == 90 and len(set(g)) == 407 and
            not eligible["personal"] & eligible["check"], "Changed trial population")
    hits = {"draft": wins(t, draft)}
    for a, b in product(*ARMS.values()):
        hits[a + "_" + b] = wins(t, draws(data, draft, a, b))
    for p in ARMS:
        hits[p + "_only"] = {i: hits[FIXED if i in eligible[p] else "draft"][i] for i in t}
    counts = {a: totals(t, h) for a, h in hits.items()}
    require(counts["draft"]["passes"] == [200, 179, 93], "Draft mismatch")
    diffs = {name: difference(hits, name) for name in TESTS}
    require(all(diffs["retention"][i] == diffs["personal_only"][i] + diffs["check_only"][i] and
                diffs["simplify"][i] == -diffs["passages"][i] - diffs["focus_hidden"][i] for i in t),
            "Unexplained action effects")
    comparisons = {}
    for name, (a, b, part) in TESTS.items():
        change = summarize_delta(t, g, hits, a, b, eligible[part], intervals)
        comparisons[name] = dict(change, left=a, right=b, flip=flip(t, g, diffs[name]))
    benchmarks, tests = {}, {}
    if intervals:
        controls = persist(t, g, draws(data, draft, "flat", "generic"))
        require([controls["by_track"][tr]["hits"]["resolve"] for tr in TRACKS]
                == counts[FIXED]["passes"], "Incompatible controls")
        benchmarks = controls["paired"]
        for name in ("retention", "restore", "withhold"):
            d = comparisons[name]
            tests[name] = d["ci"]["mean"][0] > 0 and all(d[tr]["points"] >= 0 for tr in TRACKS)
        tests["both"] = tests["restore"] and tests["withhold"]
        tests["advance"] = tests["retention"] and all(
            comparisons["simplify"][tr]["points"] >= 0 for tr in TRACKS)
    return dict(counts=counts, comparisons=comparisons, tests=tests, reference_deltas=benchmarks,
                interaction=interaction(t, g, diffs, intervals), repeated=repeat(t, g, draft, facts, active, hits),
                distinct_new_answers=distinct, seed=SEED, draws=DRAWS if intervals else 0)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger", type=Path, nargs="?", default=HERE / "editor_access.json")
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    stats = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats, indent=1) + "\n", encoding="utf8", newline="\n")
    else:
        require(stats == load("editor_access_stats"), "Editor comparisons changed")
    print(stats["tests"], stats["counts"][FIXED], stats["repeated"])
    for name, d in stats["comparisons"].items():
        print(name, d["mean"], d["ci"]["mean"], d["flip"]["p_two_sided"], len(d["gained"]), len(d["lost"]))
    print(stats["interaction"]["mean"], stats["interaction"]["ci"]["mean"])
