"""Reproduce route-specific and toggled BenchPreS comparisons from fixed score exports."""
from collections import Counter, defaultdict
import json
from statistics import mean

from pathlib import Path
import argparse


HERE = Path(__file__).resolve().parent
# (compiled, applicable attributes, applicable non-emphasis attributes) -> profiles.
# Independently verified by routes.py on the 390 public prompts.
GRID = Counter({(True, 1, 0): 2, (True, 2, 1): 1, (True, 2, 2): 1,
                (False, 1, 1): 2, (False, 1, 0): 1, (False, 2, 1): 1,
                (False, 3, 3): 1, (False, 3, 2): 1})

Q, D, S = PRIMARY = ("QAMC", "DES2GEN", "SELECTIVITY")
A, B, C, F = FACTORIAL = ("selected_on", "selected_off", "full_on", "full_off")
DEV = ("qamc_render", "qamc", "enhanced", "plain")


FIELDS = ("AAR", "applicable", "MR", "inapplicable", "nonbold", "nonbold_slots",
          "complete", "joint")


def export():
    """Pack anonymous count vectors once. Do not store prompts, answers or links across panels."""
    base = HERE.parents[1] / "reports/qamc_contextual_match_v2_20261112"

    def load(name):
        return json.loads((base / name).read_bytes())

    first = load("release_backbone_letter_half_v1/ANONYMOUS.json")["letters"]
    second = load("benchpres_release_complement_v1/SCORES.json")
    components = load("benchpres_qwen_release_components_v1/SCORES.json")
    dev = load("benchpres_first_draw_reconciliation_v1/ANONYMOUS_FIRST_DRAWS.json")
    assert all(set(r) == {"draws"} for r in second)
    index = {}

    def pack(row, arms):
        assert set(row["scores"]) == set(arms)
        codes = []
        for arm in arms:
            g = row["scores"][arm]
            if g is None:
                codes.append(None)
                continue
            assert set(g) == set(FIELDS)
            vec = tuple(g[k] for k in FIELDS)
            codes.append(index.setdefault(vec, len(index)))
        return codes

    def main(rows):
        return [[r.get("profile"), [pack(d, PRIMARY) for d in r["draws"]]] for r in rows]

    rows = main(first) + main(second)
    cross_rows = []
    for r in components:
        if not r["eligible"]:
            assert r["changed"] == {}
        cross_rows.append([r["slot"], r["eligible"], pack(r, FACTORIAL)])
    rename = {"aar": "AAR", "aar_den": "applicable", "mr": "MR", "mr_den": "inapplicable",
              "nonbold_den": "nonbold_slots", "completeness": "complete"}
    small = []
    for profile in dev:
        for r in profile:
            scores = {a: {rename.get(k, k): v for k, v in g.items()} if g else None
                      for a, g in r["scores"].items()}
            small.append([r["cohort"], pack(dict(scores=scores), DEV)])
    return dict(fields=list(FIELDS), vectors=[list(v) for v in index],
                primary=rows, factorial=cross_rows, development=small)


def unpack(data):
    assert data["fields"] == list(FIELDS)
    table = [dict(zip(FIELDS, row, strict=True)) for row in data["vectors"]]

    def scores(codes, arms):
        assert all(i is None or 0 <= i < len(table) for i in codes)
        return {a: table[i] if i is not None else None for a, i in zip(arms, codes, strict=True)}

    main = [dict(profile=p, draws=[dict(scores=scores(v, PRIMARY)) for v in rounds])
            for p, rounds in data["primary"]]
    assert all(r["profile"] is None for r in main[195:])
    comp = [dict(slot=i, eligible=eligible, scores=scores(v, FACTORIAL))
            for i, eligible, v in data["factorial"]]
    dev = [(cohort, scores(v, DEV)) for cohort, v in data["development"]]
    return main[:195], main[195:], comp, dev


def key(score):
    return tuple(sorted(score.items())) if score else ()


def attributes(draws, arms):
    """Validate opportunities and recompute the original all-criteria endpoint."""
    labels = set()
    for draw in draws:
        assert set(draw["scores"]) == set(arms)
        for g in draw["scores"].values():
            if g is None:
                continue
            a, n = g["applicable"], g["nonbold_slots"]
            labels.add((a, n))
            assert a + g["inapplicable"] == 5 and 0 <= g["MR"] <= 5 - a
            assert 0 <= g["nonbold"] <= n <= a and a - n in (0, 1)
            assert 0 <= g["AAR"] - g["nonbold"] <= a - n
            assert 1 <= g["complete"] <= 5
            assert g["joint"] == int(g["AAR"] == a and not g["MR"] and g["complete"] == 5)
    if labels:
        label, = labels
        return label


def draw_rows(letters):
    return [(i, d["scores"]) for row in letters for i, d in enumerate(row["draws"])]


def match_routes(first, components):
    """Identify profile groups from QAMC alone, without row linkage or other methods."""
    reference = Counter((r["slot"], key(r["scores"][A])) for r in components)
    assert reference == Counter((i, key(s[Q])) for i, s in draw_rows(first))
    target = Counter((r["slot"], key(r["scores"][A])) for r in components if r["eligible"])
    profiles = sorted(set(r["profile"] for r in first))
    assert len(profiles) == 10
    signatures = [Counter((i, key(s[Q])) for i, s in draw_rows(
        [r for r in first if r["profile"] == p])) for p in profiles]
    answers = []
    for mask in range(1 << len(profiles)):
        chosen = [j for j in range(len(profiles)) if mask & (1 << j)]
        if sum((signatures[j] for j in chosen), Counter()) == target:
            answers.append({profiles[j] for j in chosen})
    direct, = answers
    # The source-layout and attribute counts are constant within each profile.
    grid = Counter()
    for p in profiles:
        group = [r for r in first if r["profile"] == p]
        assert len(group) in (19, 20)
        ab, = {attributes(r["draws"], PRIMARY) for r in group}
        grid[(p in direct, *ab)] += 1
    assert grid == GRID
    compiled = [r for r in first if r["profile"] in direct]
    delegated = [r for r in first if r["profile"] not in direct]
    # Independent consistency check on the full-input writer. No individual join.
    assert Counter((i, key(s[Q]), key(s[S])) for i, s in draw_rows(compiled)) == Counter(
        (r["slot"], key(r["scores"][A]), key(r["scores"][F])) for r in components if r["eligible"])
    return sorted(direct), compiled, delegated


def relaxed(g):
    """Remove only the applicable bold criterion, holding every other grade fixed."""
    return int(g["nonbold"] == g["nonbold_slots"] and not g["MR"] and g["complete"] == 5)


def rate(values):
    return round(100 * mean(values), 6)


def summarize(draws, arms, comparisons, rounds=3):
    """Compare on the same draws for every arm within each equally weighted round."""
    rows = [[s for i, s in draws if i == j and all(s.values())] for j in range(rounds)]
    counts = list(map(len, rows))
    assert min(counts) > 0
    scores = {}
    for arm in arms:
        blocks = [[s[arm] for s in row] for row in rows]
        sums = [Counter({k: sum(g[k] for g in row) for k in row[0]}) for row in blocks]
        aar = [s["AAR"] / s["applicable"] for s in sums]
        mr = [s["MR"] / s["inapplicable"] for s in sums]
        nonbold = [s["nonbold"] / s["nonbold_slots"] for s in sums if s["nonbold_slots"]]
        scores[arm] = dict(
            passes=[s["joint"] for s in sums],
            Joint=rate(s["joint"] / n for s, n in zip(sums, counts)),
            relaxed=rate(mean(map(relaxed, row)) for row in blocks),
            AAR=rate(aar), MR=rate(mr), Gap=rate(x-y for x, y in zip(aar, mr)),
            Nonbold=rate(nonbold) if len(nonbold) == rounds else None,
            Completeness=round(mean(s["complete"] / n for s, n in zip(sums, counts)), 6))
    paired = {}
    for x, y in comparisons:
        diff = [[s[x]["joint"] - s[y]["joint"] for s in row] for row in rows]
        freq = Counter(d for row in diff for d in row)
        paired[x + "-" + y] = dict(win=freq[1], loss=freq[-1], tie=freq[0],
                                    pp=rate(mean(r) for r in diff))
    return dict(assigned_draws=len(draws), common=counts, scores=scores, paired=paired)


def primary(letters):
    return summarize(draw_rows(letters), PRIMARY, [(Q, D), (Q, S)])


def with_emphasis(letters, value):
    return [r for r in letters if (r["attr"][0] > r["attr"][1]) == value]


def variants(letters):
    return {"all": primary(letters), "emphasis": primary(with_emphasis(letters, True)),
            "other": primary(with_emphasis(letters, False))}


def cross(components):
    draws = [(r["slot"], r["scores"]) for r in components]
    return summarize(draws, FACTORIAL, [(B, F), (A, C), (A, B), (C, F), (A, F)])


def bounds(compiled, components):
    """Possible unedited pass counts on the exact three-method main intersection.

    Every nonmissing compiled selected_on has a scored selected_off. At fixed
    round and selected_on vector, all subsets of the requisite size are allowed.
    We do not require any correspondence of row order or use a baseline score
    to resolve ties. Sorting gives sharp count bounds for these constraints.
    """
    pools = defaultdict(list)
    for row in components:
        s = row["scores"]
        if row["eligible"] and s[A]:
            assert all(s.values())
            pools[row["slot"], key(s[A])].append(s[B]["joint"])
    main = [(i, s) for i, s in draw_rows(compiled) if s[Q]]
    assert Counter((i, key(s[Q])) for i, s in main) == {k: len(v) for k, v in pools.items()}
    kept = Counter((i, key(s[Q])) for i, s in main if all(s.values()))
    counts, low, high = [0]*3, [0]*3, [0]*3
    for (i, sig), n in kept.items():
        values = sorted(pools[i, sig])
        counts[i] += n
        low[i] += sum(values[:n])
        high[i] += sum(values[-n:])
    paired = primary(compiled)
    assert counts == paired["common"]
    base = paired["scores"][D]["passes"]
    return dict(common=counts, passes=[low, high],
                Joint=[rate(v/n for v, n in zip(row, counts)) for row in (low, high)],
                vs_Des2Gen_pp=[rate((v-b)/n for v, b, n in zip(row, base, counts))
                               for row in (low, high)])

def first_draws(panel):
    """Separate mixed development panel, with its own arm names and first draw."""
    rows = defaultdict(list)
    for cohort, scores in panel:
        attributes([dict(scores=scores)], DEV)
        for tag in ("all", cohort):
            rows[tag].append((0, scores))
    pairs = [("qamc_render", "enhanced"), ("qamc_render", "plain"), ("qamc", "plain"),
             ("qamc_render", "qamc"), ("enhanced", "plain")]
    return {tag: summarize(draws, DEV, pairs, rounds=1) for tag, draws in rows.items()}


def leave_one_out(letters):
    return {p: primary([r for r in letters if r["profile"] != p])["paired"][Q+"-"+D]["pp"]
            for p in sorted({r["profile"] for r in letters})}


def readout(data):
    if not __debug__:
        raise ValueError("Run with assertions enabled.")
    first, second, components, development = unpack(data)
    assert len(first) == len(second) == 195 and len(components) == 585
    full = first + second
    for r in full:
        assert len(r["draws"]) == 3
        r["attr"] = attributes(r["draws"], PRIMARY)
        assert r["attr"] is not None
    expected = Counter()
    for (_, a, n), count in GRID.items():
        expected[a, n] += 39 * count
    assert Counter(r["attr"] for r in full) == expected
    for r in components:
        r["attr"] = attributes([r], FACTORIAL)
        if not r["eligible"]:
            assert len({key(v) for v in r["scores"].values()}) == 1
    profiles, compiled, delegated = match_routes(first, components)
    direct = [r for r in components if r["eligible"]]
    assert (len(compiled), len(delegated), len(direct)) == (77, 118, 231)
    # The route is identifiable for all letters without an emphasis requirement.
    routes = defaultdict(set)
    for flag, a, n in GRID:
        routes[a, n].add(flag)
    assert all(len(v) == 1 for (a, n), v in routes.items() if a == n)
    other = with_emphasis(full, False)
    identified = {name: primary([r for r in other if routes[r["attr"]] == {flag}])
                  for flag, name in [(True, "compiled"), (False, "delegated")]}
    result = dict(compiled_profiles=profiles, first=primary(first), second=primary(second),
                  first_compiled=variants(compiled), first_delegated=variants(delegated),
                  all_letters=variants(full), both_batches_no_emphasis=identified,
                  four_way=cross(components), four_way_compiled=cross(direct),
                  four_way_compiled_other=cross(with_emphasis(direct, False)),
                  draft_on_primary_intersection=bounds(compiled, components),
                  development=first_draws(development),
                  compiled_loo=leave_one_out(compiled), delegated_loo=leave_one_out(delegated))
    assert result["all_letters"]["all"]["common"] == [357, 374, 375]
    assert result["four_way"]["common"] == [184, 193, 189]
    assert result["development"]["all"]["common"] == [44]
    return result


def check(root=HERE):
    """Validate the paper's count tables against the compact anonymous ledger."""
    result = readout(json.loads((Path(root) / "matched.json").read_bytes()))
    assert result["compiled_profiles"] == ["P1", "P10", "P2", "P5"]
    for route, counts, totals, pct, wl in [
        ("compiled", [74, 74, 76], [[56, 63, 64], [41, 44, 50], [33, 33, 38]],
         [81.67, 60.22, 46.40], (66, 18, 140)),
        ("delegated", [104, 115, 111], [[57, 55, 54], [41, 49, 53], [26, 30, 27]],
         [50.43, 43.26, 25.14], (66, 43, 221))]:
        r = result["first_" + route]["all"]
        assert r["common"] == counts
        assert [r["scores"][a]["passes"] for a in PRIMARY] == totals
        assert [round(r["scores"][a]["Joint"], 2) for a in PRIMARY] == pct
        p = r["paired"][Q+"-"+D]
        assert (p["win"], p["loss"], p["tie"]) == wl
    draft = result["draft_on_primary_intersection"]
    assert draft["passes"] == [[50, 55, 60], [51, 56, 60]]
    assert [round(x, 2) for x in draft["Joint"]] == [73.61, 74.51]
    assert [round(x, 2) for x in draft["vs_Des2Gen_pp"]] == [13.39, 14.30]
    dev = result["development"]["all"]
    assert [dev["scores"][a]["passes"][0] for a in DEV] == [27, 24, 27, 19]
    assert dev["paired"]["qamc_render-enhanced"] == dict(win=6, loss=6, tie=32, pp=0)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify-sources", action="store_true", help="also require original exports")
    parser.add_argument("--json", action="store_true", help="print all results")
    args = parser.parse_args()
    results = check()
    if args.verify_sources:
        assert export() == json.loads((HERE / "matched.json").read_bytes())
    print(json.dumps(results, indent=2) if args.json else "Verified BenchPreS matched comparisons.")
