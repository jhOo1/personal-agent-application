"""All-assigned sensitivity without linking any anonymous draws across panels."""
import json
from pathlib import Path

from matched import A, B, D, HERE, Q, check, draw_rows, match_routes, unpack


def counts(rows, method):
    summary = []
    for i in range(3):
        grades = [s[method] for j, s in rows if j == i]
        passed = sum(g["joint"] for g in grades if g is not None)
        missing = grades.count(None)
        summary.append((len(grades), passed, missing))
    return summary


def gap(left, right):
    n, x, nx = (sum(v) for v in zip(*left))
    m, y, ny = (sum(v) for v in zip(*right))
    assert [r[0] for r in left] == [r[0] for r in right] and n == m
    assert len({r[0] for r in left}) == 1  # equal-weight rounds
    return dict(left=left, right=right, missing_as_failure_pp=(x-y)*100/n,
                arbitrary_missing_pp=[(x-y-ny)*100/n, (x+nx-y)*100/n])


def sensitivity(root=HERE):
    root = Path(root)
    check(root)
    first, _, comp, _ = unpack(json.loads((root / "matched.json").read_bytes()))
    _, direct, delegated = match_routes(first, comp)
    four = [(r["slot"], r["scores"]) for r in comp if r["eligible"]]
    main = draw_rows(direct)
    gate = draw_rows(delegated)
    assert counts(four, A) == counts(main, Q)
    assert all((s[A] is None) == (s[B] is None) for _, s in four)
    assert counts(four, B) == [(77, 52, 1), (77, 57, 0), (77, 60, 1)]
    assert counts(main, D) == [(77, 42, 2), (77, 44, 3), (77, 51, 0)]
    assert counts(main, Q) == [(77, 58, 1), (77, 65, 0), (77, 64, 1)]
    assert counts(gate, Q) == [(118, 60, 10), (118, 55, 2), (118, 54, 5)]
    assert counts(gate, D) == [(118, 46, 4), (118, 51, 0), (118, 55, 0)]
    return {"compiled_draft_vs_Des2Gen": gap(counts(four, B), counts(main, D)),
            "compiled_delivery_vs_Des2Gen": gap(counts(main, Q), counts(main, D)),
            "delegated_vs_Des2Gen": gap(counts(gate, Q), counts(gate, D))}


if __name__ == "__main__":
    print(json.dumps(sensitivity(), indent=2))
