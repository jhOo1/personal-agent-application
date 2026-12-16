"""Export privately once, then use verify(path, pinned_digest) with Python stdlib only.

Rows contain release split/index, integer question cluster, preference count,
and Micro count, exact match, severity and UPB for Des2Gen then QAMC.
The final file digest must be pinned independently in the manuscript build.
"""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
from random import Random

MANIFEST = "fdac789092cee9b3eefa44ff837de2f29b29d2ccfa94a0910fc62e9a362e8b83"
CANDIDATE = "e212ef7e47aa4ed3e2f9a501d418382905619e3ff67fb9727d14085cfc9d0f92"
ARCHIVED = "5d9829f6e6dbc06cd6cd8b2b454d0d41dfb8e3c2b217fcd34a5aeb1ff3e6ed5e"
LOCK = {
    "des2gen_remaining.py": "1cf8c0ebf6ab041b75b38fd7626c2b190c2ad0e33867725fae3fbf63aaa6c198",
    "des2gen_remaining_results.py": "f21dbb5be1bbf253ec8adede73a31ba5eed82e9a8655fb709233e355fa1e6823",
    "comparators.py": "6fd0b1df3406bf0b8b364d7fc94bc35fdf20ac53afed7114726b52d2906b3c1c",
    "paired_jobs.py": "31c4da0093f66ba9077ad30c6d460618dcd11e3b2213936cde635b7f8135d8df",
}
OLD = ("explicit-single", "implicit-multi")
GROUPS = ("explicit-multi", "explicit-single", "implicit-multi", "implicit-single")
LABELS = [f"{g}-{i:03d}" for g in GROUPS for i in range(150)]
FIELDS = ("Micro", "Macro", "Judge", "UPB")
SEED, DRAWS = 20261215, 10000


def digest(data):
    return sha256(json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def check(ok, why):
    if not ok:
        raise ValueError(why)


def validate(rows):
    check(type(rows) is list and len(rows) == 600, "Expected all 600 presentations")
    for label, row in zip(LABELS, rows, strict=True):
        check(type(row) is list and len(row) == 11 and row[0] == label, "Wrong row or release order")
        _, q, n, *grades = row
        check(type(q) is int and 0 <= q < 185 and type(n) is int and n >= 1, "Invalid cluster or size")
        for m, a, j, u in (grades[:4], grades[4:]):
            check(type(m) is int and 0 <= m <= n and type(a) is int and a == int(m == n)
                  and all(type(v) in (float, int) and 0 <= v <= 5 for v in (j, u)), "Invalid score")
    check(digest([v[:3] + v[7:] for v in rows]) == CANDIDATE, "QAMC or release index changed")
    check(digest([[v[0], *v[3:7]] for v in rows if v[0].startswith(OLD)]) == ARCHIVED,
          "Archived comparison changed")


def calculate(rows):
    validate(rows)
    result = {}
    for method, start in (("des2gen", 3), ("candidate", 7)):
        result[method] = {}
        for group in ("explicit", "implicit", "overall"):
            part = [v for v in rows if group == "overall" or v[0].startswith(group)]
            n, m = len(part), sum(v[2] for v in part)
            h, a, j, u = [sum(v[start+i] for v in part) for i in range(4)]
            values = (100*h/m, 100*a/n, j/n, u/n)
            result[method][group] = {f: round(values[i], 6) for i, f in enumerate(FIELDS)
                                     if i < 3 or group == "overall"}
    cells = defaultdict(lambda: [0]*6)
    for v in rows:
        cell = cells[v[1]]
        cell[0] += v[2]
        cell[1] += 1
        for i in range(4):
            cell[2+i] += v[7+i] - v[3+i]
    check(len(cells) == 185 and sum(v[2] for v in rows) == 1906, "Incomplete clusters")
    rng = Random(SEED)
    blocks = [cells[q] for q in sorted(cells)]
    samples = [[] for _ in FIELDS]
    for _ in range(DRAWS):
        totals = list(map(sum, zip(*rng.choices(blocks, k=len(blocks)), strict=True)))
        for i, scale in enumerate((100, 100, 1, 1)):
            samples[i].append(scale*totals[i+2]/totals[0 if i == 0 else 1])
    metrics = {}
    for i, field in enumerate(FIELDS):
        left, right = [sum(v[k+i] for v in rows) for k in (3, 7)]
        denom = 1906 if i == 0 else 600
        signs = [(v[7+i] - v[3+i]) * (1 if i < 2 else -1) for v in rows]
        samples[i].sort()
        metrics[field] = dict(denominator=denom, des2gen=left, candidate=right,
                              better=sum(x > 0 for x in signs), worse=sum(x < 0 for x in signs),
                              delta=round((100 if i < 2 else 1)*(right-left)/denom, 4),
                              ci=[round(samples[i][int(p*DRAWS)], 2) for p in (.025, .975)])
    return dict(**result, paired=dict(n=600, questions=len(cells), metrics=metrics))


def verify(path, pinned_digest):
    data = json.loads(Path(path).read_bytes())
    check(digest(data) == pinned_digest, "Changed anonymous data")
    check(set(data) == {"manifest", "rows"} and data["manifest"] == MANIFEST, "Wrong study")
    return calculate(data["rows"])


def export(private, output=None):
    for name, expected in LOCK.items():
        raw = Path(__file__).with_name(name).read_bytes().replace(b"\r\n", b"\n")
        check(sha256(raw).hexdigest() == expected, "Changed dependency " + name)
    import des2gen_remaining_results as r
    assets = private / "decision_use_v1" / "assets"
    manifest = private / "des2gen-remaining" / r.d.NAME / "manifest.json"
    check(digest(json.loads(manifest.read_bytes())) == MANIFEST, "Changed job manifest")
    groups = r.OLD | r.d.GROUPS
    roster = dict(r.d.cases(assets, groups))
    qamc = r.candidate(roster)
    control = r.archived(private, roster)
    if output is None:
        # Offline self-test uses the candidate as a synthetic second arm for uncollected rows.
        # No live results read, no output file or estimates produced.
        control.update({k: s for k, (_, _, s) in qamc.items() if k not in control})
    else:
        control.update(r.fresh(private, assets, roster))
    rows = [[k, q, n, *[s[f] for s in (control[k], other) for f in FIELDS]]
            for k, (q, n, other) in sorted(qamc.items())]
    check(calculate(rows) == r.panel(qamc, control, groups), "Private and public settlement differ")
    if output is None:
        for bad in (rows[:-1], rows[::-1], [rows[0][:3]+[None]+rows[0][4:]]+rows[1:]):
            try:
                validate(bad)
            except ValueError:
                continue
            raise ValueError("Invalid fixture accepted")
        print("Frozen inputs and synthetic cross-check passed")
        return
    data = dict(manifest=MANIFEST, rows=rows)
    with output.open("x", encoding="ascii") as f:
        json.dump(data, f, separators=(",", ":"), allow_nan=False)
        f.write("\n")
    print("Canonical SHA-256", digest(data))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    create = commands.add_parser("export")
    create.add_argument("private", type=Path)
    create.add_argument("output", type=Path)
    commands.add_parser("self-test").add_argument("private", type=Path)
    verify_cmd = commands.add_parser("verify")
    verify_cmd.add_argument("data", type=Path)
    verify_cmd.add_argument("digest")
    args = parser.parse_args()
    if args.action == "verify":
        print(json.dumps(verify(args.data, args.digest), indent=2))
    elif args.action == "export":
        export(args.private, args.output)
    else:
        export(args.private)
