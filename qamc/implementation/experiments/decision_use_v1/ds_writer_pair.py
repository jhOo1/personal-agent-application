"""Recover the Qwen writer's original judgments, then align the optional GLM replay."""
from pathlib import Path
import sys

from ds_writer_inputs import configure, read
from ds_writer_replay import replay

HERE = Path(__file__).resolve().parent
FIELDS = ("Micro", "Macro", "Judge", "FB", "UPB", "RII", "LF", "VG")


def original(private):
    if not __debug__:
        raise ValueError("Validation checks required")
    args = configure(private)
    import des2gen_remaining_results as d
    from unified_grading_results import validate
    from support_results import load
    roster = dict(d.d.cases(args.assets, {**d.OLD, **d.d.GROUPS}))
    control = {**d.archived(private, roster), **d.fresh(private, args.assets, roster)}
    candidate = d.candidate(roster)
    direct = {k: v["grade"] for k, v in load("selected_direct")["rows"].items() if k in roster}
    assert len(direct) == 42 and len(roster) == len(control) == 600
    original_rows = {k: v for k, *v in load("des2gen_pairs")["rows"]}
    assert set(original_rows) == set(roster)
    rows = []
    for key in sorted(roster):
        q, n, verified = candidate[key]
        assert original_rows[key] == [q, n, *[s[f] for s in (control[key], verified) for f in d.FIELDS]]
        light = direct.get(key, verified)
        validate({"v41": control[key], "candidate": light}, n)
        rows.append([q, n, [[s[f] for f in FIELDS] for s in (control[key], light)]])
    assert [sum(r[2][a][1] for r in rows) for a in (0, 1)] == [392, 474]
    return rows


def main():
    rows = original(Path(sys.argv[1]).resolve())
    if len(sys.argv) == 2:
        print("Original Qwen main grades verified", len(rows))
        return
    if len(sys.argv) != 4:
        raise SystemExit("ds_writer_pair.py PRIVATE [GLM_EXPORT PAIRED_EXPORT]")
    from paired_jobs import b
    glm = read(Path(sys.argv[2]))
    for row, (q, n, pair) in zip(rows, glm, strict=True):
        assert row[:2] == [q, n]
        row.append(pair)
    for model, result in replay(rows).items():
        print(model, result["Macro"])
    b.fill.save(Path(sys.argv[3]), rows)


if __name__ == "__main__":
    main()
