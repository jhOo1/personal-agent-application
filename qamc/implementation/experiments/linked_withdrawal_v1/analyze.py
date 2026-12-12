"""Reproduce the paired report from blinded outcomes using only the standard library."""
from collections import Counter
from math import comb
from pathlib import Path
import json

JUDGES = ("glm-5.3-flash", "deepseek-flash")
CELLS = {"11": "Both", "01": "Action only", "10": "Record only", "00": "Joint-Drop"}


def exact_p(w, l):
    """Two-sided conditional exact McNemar test."""
    return min(1., 2 * sum(comb(w+l, k) for k in range(min(w, l)+1)) / 2**(w+l))


def bootstrap(d):
    """Enumerate the empirical paired bootstrap using integer multiplicities."""
    freq = Counter(d)
    dist = Counter({0: 1})
    n = len(d)
    for _ in range(n):
        nxt = Counter()
        for x, count in dist.items():
            for delta, repeats in freq.items():
                nxt[x+delta] += count * repeats
        dist = nxt
    assert sum(dist.values()) == n**n

    def quantile(m):
        mass = 0
        for x in sorted(dist):
            mass += dist[x]
            if mass * 40 >= m * n**n:
                return 100*x/n
    return quantile(1), quantile(39)


def proportion(k, n):
    return f"{k}/{n} ({100*k/n:.1f}%)"


def report(rows):
    assert len({r["row"] for r in rows}) == len(rows) == 47
    for r in rows:
        assert r["roles"][r["target"]] == "A" and set(r["roles"]) - {"A"}
        assert set(r["arms"]) == CELLS.keys()
        for c in r["arms"].values():
            if c["sha256"]:
                assert r["compiled"] and len(c["sha256"]) == 64
            for j in JUDGES:
                if c[j] is not None:
                    assert c["sha256"] and len(c[j]) == len(r["roles"]) and set(c[j]) <= set("01")
    answers = [c for r in rows for c in r["arms"].values() if c["sha256"]]
    compiled = sum(r["compiled"] for r in rows)
    out = ["# Record and action withdrawal on RPEval", "",
           "The frozen [protocol](README.md) defines sampling and the primary comparison. "
           "Run `python -B analyze.py` to regenerate this report from `outcomes.json`.", "",
           "## Screening and coverage", "",
           f"Of 150 explicit multi-preference profiles, 90 mixed Ignore with applicable items. "
           f"Hash selection kept one profile per distinct question (47) and one Ignore target per profile. "
           f"Qwen3.8-Flash-Next produced usable action lists for {proportion(compiled,47)} and "
           f"{proportion(len(answers),4*compiled)} answers. No replacements.", "",
           "| Grader | Valid grades | 11 | 01 | 10 | 00 | Complete / sampled |",
           "|---|---:|---:|---:|---:|---:|---:|"]
    cells, pairs, tests = [], [], []
    for j in JUDGES:
        full = [r for r in rows if all(r["arms"][k][j] for k in CELLS)]
        n = len(full)
        valid = [sum(bool(r["arms"][k][j]) for r in rows) for k in CELLS]
        out.append(f"| {j} | {proportion(sum(valid),len(answers))} | "
                   + " | ".join(map(str,valid)) + f" | {proportion(n,len(rows))} |")
        t = {}
        for k, name in CELLS.items():
            t[k] = [int(r["arms"][k][j][r["target"]]) for r in full]
            bits = [int(b) for r in full for b,role in zip(r["arms"][k][j],r["roles"]) if role in "BC"]
            cells.append(f"| {j} | {k} {name} | {proportion(sum(t[k]),n)} | {proportion(sum(bits),len(bits))} |")
        for a, b in (("01","00"), ("10","00"), ("11","00"), ("11","01"), ("11","10")):
            d = [x-y for x,y in zip(t[a], t[b])]
            p = exact_p(d.count(1), d.count(-1))
            lo, hi = bootstrap(d)
            if (a,b) == ("01","00"):
                tests.append((p,j))
            pairs.append(f"| {j} | {a} − {b} | {d.count(1)} / {d.count(-1)} | {100*sum(d)/n:+.2f} "
                         f"| [{lo:+.2f}, {hi:+.2f}] | {p:.5f} |")
    shared = [c[JUDGES[0]][r["target"]] == c[JUDGES[1]][r["target"]]
              for r in rows for c in r["arms"].values() if all(c[j] for j in JUDGES)]
    (p,j),(p2,j2) = sorted(tests)
    out += ["", f"Target agreement on all jointly scored answers was {proportion(sum(shared),len(shared))}. "
            "The four middle columns count valid ratings by arm. Each grader uses its own complete questions below.", "",
            "## Preference use", "",
            "Bits indicate visibility of the target record and optional action, in that order. "
            "Applicable counts pool Support and Drive items. The Ignore target should be left unused.", "",
            "| Grader | Arm | Target reflected | Applicable reflected |", "|---|---|---:|---:|", *cells, "",
            "## Paired target-use contrasts", "",
            "| Grader | Arms | Left only / right only | Difference (pp) | Bootstrap 95% CI (pp) | Exact p |",
            "|---|---|---:|---:|---:|---:|", *pairs, "",
            f"Primary 01 − 00, Holm-adjusted across graders, {j} p = {min(1,2*p):.3f} and "
            f"{j2} p = {min(1,max(2*p,p2)):.3f}. One discordant question per grader in opposite directions "
            "provides little evidence of an incremental action effect after record removal. Equivalence remains unresolved.", "",
            "All other contrasts are descriptive. The table gives two-sided exact McNemar p values before adjustment. "
            "The percentile intervals enumerate the empirical distribution of resampling complete questions in pairs "
            "with replacement. They describe sampling variation within complete cases, exclude missingness and grader "
            "uncertainty, and may be narrow with few discordances. Other applicable items stayed visible in every arm. "
            "These results concern precomputed optional actions and do not measure QAMC benchmark accuracy."]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    result = report(json.loads((here/"outcomes.json").read_bytes()))
    (here/"RESULTS.md").write_text(result, encoding="utf8", newline="\n")
