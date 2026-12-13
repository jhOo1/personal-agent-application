"""Report by question, never by number of calls, with no grader averaging."""
from collections import Counter
from math import comb
from pathlib import Path
import json
import random
import sys

HERE = Path(__file__).resolve().parent
GRADERS = ["glm-5.3-flash", "deepseek-flash"]
ARMS = ("empty", "irrelevant", "full", "applicable", "double", "withheld", "writer", "qamc")


def exact(row, k, judge):
    x = row["arms"][k][judge]
    return int(x == "".join("0" if role == "A" else "1" for role in row["roles"]))


def pairs(a, b):
    assert len(a) == len(b) and a
    diffs = [x - y for x, y in zip(a, b)]
    win, loss = diffs.count(1), diffs.count(-1)
    n = win + loss
    p = min(1., 2 * sum(comb(n, k) for k in range(min(win, loss) + 1)) / (2 ** n))
    rng = random.Random(4701)
    boot = sorted(100 * sum(rng.choices(diffs, k=len(a))) / len(a) for _ in range(10000))
    return [sum(a), sum(b), win, loss, f"{100*sum(diffs)/len(a):+.2f}",
            f"[{boot[249]:+.2f}, {boot[9749]:+.2f}]", f"{p:.5g}"]


def cell(row, k, judge, which):
    return row["arms"][k][which][judge]


def by_role(rows, k, judge):
    out = []
    for role in "ABC":
        bits = [v for row in rows if (v0 := row["arms"][k][judge]) is not None
                for v, r in zip(v0, row["roles"]) if r == role]
        out.append(f"{bits.count('0' if role=='A' else '1')}/{len(bits)}")
    return out


def complete(row, k, judge):
    return bool(row["arms"][k][judge])


def joint_suit(row, judges):
    return all(cell(row, k, j, w) is not None for k in ("writer", "withheld")
               for j in judges for w in ("orig", "alt"))


def suit(rows, judges):
    rows = [r for r in rows if joint_suit(r, judges)]
    def passed(r, k, w):
        return all(cell(r, k, j, w) == "1" for j in judges)

    totals = [len(rows)]
    for a, b in (("writer", "withheld"), ("withheld", "writer")):
        via = [r for r in rows if passed(r, a, "orig") and
               all(cell(r, b, j, "orig") == "0" for j in judges)]
        totals.extend([sum(passed(r, a, "orig") for r in rows), len(via),
                       sum(passed(r, a, "alt") for r in via),
                       sum(passed(r, a, "alt") and passed(r, a, "orig") for r in rows)])
    return totals


def role_pairs(rows, judge):
    result = []
    for role in "ABC":
        sample = [r for r in rows if role in r["roles"] and
                  all(complete(r,k,judge) for k in ("writer","withheld"))]
        good = "0" if role == "A" else "1"
        vectors = [[int(all(b == good for b,t in zip(r["arms"][k][judge],r["roles"]) if t == role))
                    for r in sample] for k in ("writer","withheld")]
        result.append([role, len(sample), *pairs(*vectors)])
    return result


def tables(rows):
    print("## Coverage")
    print("Unique questions", len(rows), "terminal changes", sum(bool(r["qamc"].get("changed")) for r in rows))
    print("Actions", dict(Counter(r["qamc"]["action"] for r in rows)))
    print("Delivered texts equal raw writer", sum(r["arms"]["writer"]["sha256"] is not None and
          r["arms"]["writer"]["sha256"] == r["arms"]["qamc"]["sha256"] for r in rows))
    for judge in GRADERS:
        print("\n##", judge)
        print("| Condition | Graded | Ignore avoided | Support used | Drive used | Whole / assigned |")
        print("|---|---:|---:|---:|---:|---:|")
        for k in ARMS:
            print("|", " | ".join([k, str(sum(complete(r,k,judge) for r in rows)),
                                    *by_role(rows,k,judge), f"{sum(exact(r,k,judge) for r in rows)}/{len(rows)}"]), "|")
        print("\n| Contrast | Paired grades | X | Y | Wins | Losses | pp | 95% CI | p |")
        print("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
        for a, b in [("writer", "withheld"), ("qamc", "double"), ("qamc", "empty"),
                     ("qamc", "full"), ("applicable", "full"), ("applicable", "irrelevant")]:
            vals = pairs(*[[exact(r, k, judge) for r in rows] for k in (a, b)])
            n = sum(complete(r,a,judge) and complete(r,b,judge) for r in rows)
            print("|", " | ".join(map(str, [f"{a} vs {b}", n, *vals])), "|")
        print("\nExploratory complete-pair success on every record of a given role")
        for stat in role_pairs(rows, judge):
            print(" ".join(map(str, stat)))
        print("\nPaired results by composition (n, changes to input, passes, control passes)")
        for stratum in ("AB", "AC", "ABC"):
            group = [r for r in rows if set(r["roles"]) == set(stratum)]
            print(stratum, len(group), sum(bool(r["qamc"].get("changed")) for r in group),
                  *(sum(exact(r,k,judge) for r in group) for k in ("writer","withheld")))
    print("\n## Suitability")
    print("| Grader | Complete | Original | Only writer | Of which alternative | Both profiles | Withheld | Only withheld | Of which alternative | Both profiles |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for js in ([GRADERS[0]], [GRADERS[1]], GRADERS):
        print("|", " | ".join(map(str, [" & ".join(js), *suit(rows, js)])), "|")
    print("\nPaired suitability on original profiles with all four judgments")
    for m in GRADERS:
        complete_rows = [r for r in rows if joint_suit(r,[m])]
        print(m, pairs(*[[int(cell(r,k,m,"orig")) for r in complete_rows]
                          for k in ("writer","withheld")]))
    print("\n## Same text, two profiles")
    for a, b in (("writer","withheld"),("withheld","writer")):
        wins=[r for r in rows if all(cell(r,a,m,"orig")=="1" and cell(r,b,m,"orig")=="0" for m in GRADERS)]
        shared=[r for r in wins if all(cell(r,a,m,"alt")=="1" for m in GRADERS)]
        strict=[r for r in shared if all(cell(r,b,m,"alt")=="1" for m in GRADERS)]
        print(a, "only",len(wins),"shared",len(shared),"both drafts pass alternative",len(strict))
        common = [r for r in shared if all(complete(r,a,m) for m in GRADERS)]
        print("Shared with both use grades",len(common),"both fail exact use",
              sum(all(not exact(r,a,m) for m in GRADERS) for r in common))
    print("\n## Agreement")
    for k in ("writer","withheld"):
        common = [r for r in rows if all(complete(r,k,j) for j in GRADERS)]
        print(k,"whole use",sum(exact(r,k,GRADERS[0])==exact(r,k,GRADERS[1]) for r in common),"/",len(common))
        for w in ("orig","alt"):
            common = [r for r in rows if all(cell(r,k,j,w) is not None for j in GRADERS)]
            print(k,w,sum(cell(r,k,GRADERS[0],w)==cell(r,k,GRADERS[1],w) for r in common),"/",len(common))


if __name__ == "__main__":
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "outcomes.json"
    data = json.loads(source.read_bytes())
    assert len({r["row"] for r in data}) == len(data)
    assert all("A" in r["roles"] and set(r["roles"]) & set("BC") for r in data)
    tables(data)
