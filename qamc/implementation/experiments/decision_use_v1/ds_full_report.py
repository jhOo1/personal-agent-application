"""Offline paired report for end-to-end DeepSeek RPEval. No text or keys in the export."""
from argparse import ArgumentParser
import csv
from pathlib import Path
import json

import two_writer_report as tw
from ds_full_run import FIELDS, JUDGES, WRITER

CELLS = ("DS-full-Qwen", "DS-full-GLM")


def join(folder):
    old = tw.read(tw.HERE / "two_writer_scores.json")
    tw.validate(old)
    inputs = []
    for method in tw.METHODS:
        obj = json.loads((folder / ("ds_full_"+method+".json")).read_bytes())
        assert obj["method"] == method and obj["backbone"] == WRITER
        assert tuple(obj["judges"]) == JUDGES and tuple(obj["fields"]) == FIELDS
        assert len(obj["rows"]) == 600 and all(len(r) == 4 for r in obj["rows"])
        inputs.append(obj["rows"])
    rows = []
    for ref, *group in zip(old, *inputs, strict=True):
        assert all(row[:2] == ref[:2] for row in group)
        rows.append([*ref[:2], *[row[2:] for row in group]])
    tw.validate(rows, CELLS)
    return rows


def summarize(rows):
    results = tw.report(rows, CELLS)
    for key, cell in results.items():
        print(key, "Macro counts", {m: cell[m]["overall"]["correct"] for m in tw.METHODS})
        top = max(tw.METHODS[:-1], key=lambda m: cell[m]["overall"]["correct"])
        print("QAMC", cell["QAMC"]["overall"], "vs", top, cell[top]["macro_contrast"])
    return results


def export_table(results, output):
    """Write presentation-level and position-level summaries for every region."""
    with output.open("w", newline="", encoding="utf-8") as f:
        table = csv.writer(f, lineterminator="\n")
        table.writerow(["Generator", "Grader", "Method", "Split", "Presentations", "Positions",
                        "Correct positions", "Correct answers", "Micro (%)", "Macro (%)", "Sev", "UPB",
                        "QAMC gains", "QAMC losses", "QAMC minus method (pp)", "CI low (pp)",
                        "CI high (pp)", "Sign flip p", "Holm p"])
        for j, cell in enumerate(CELLS):
            for name, byregion in results[cell].items():
                for split in tw.REGIONS:
                    s = byregion[split]
                    contrast = [""] * 7
                    if split == "overall" and "macro_contrast" in byregion:
                        c = byregion["macro_contrast"]
                        contrast = [c["gains"], c["losses"], c["pp"], *c["ci95"], c["p"], c["holm"]]
                    table.writerow([WRITER, JUDGES[j], name, split, s["n"], s["positions"], s["hits"],
                                    s["correct"], s["Micro"], s["Macro"], s["Sev"], s["UPB"], *contrast])


def compare_controller(rows):
    old = tw.read(tw.HERE / "two_writer_scores.json")
    tw.validate(old)
    delta = {}
    for m, method in enumerate(tw.METHODS):
        data = [[*r[:2], prev[m+2][2:], r[m+2]] for prev,r in zip(old,rows,strict=True)]
        delta[method] = {name: tw.effect(data, 0, j) for j, name in enumerate(CELLS)}
    return delta


def qamc_only(path):
    old = tw.read(tw.HERE / "two_writer_scores.json")
    tw.validate(old)
    arm = json.loads(path.read_bytes())
    assert arm["method"] == "QAMC" and arm["backbone"] == WRITER
    assert tuple(arm["judges"]) == JUDGES and tuple(arm["fields"]) == FIELDS
    paired = []
    for prev, new in zip(old, arm["rows"], strict=True):
        assert prev[:2] == new[:2] and len(new) == 4
        for obs in new[2:]:
            assert 0 <= obs[0] <= new[1] and obs[1] == int(obs[0] == new[1])
            assert len(obs) == 8 and all(0 <= v <= 5 for v in obs[2:])
        paired.append([*new[:2], prev[-1][:2], prev[-1][2:], new[2:]])
    for j, judge in enumerate(JUDGES):
        print(judge)
        for i, label in enumerate(("Qwen", "Writer only", "Full DeepSeek")):
            single = paired[150:300] + paired[450:]
            multi = paired[:150] + paired[300:450]
            print(label, tw.stats(paired, j, i),
                  "single/multi", [tw.stats(g, j, i)["correct"] for g in (single, multi)])
        print("Full minus writer only", tw.effect(paired, 1, j))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("exports", nargs="?", type=Path, help="Folder with five offline replay exports")
    parser.add_argument("--qamc-only", action="store_true", help="Paired comparison of three QAMC arms")
    parser.add_argument("--save", type=Path, help="Save anonymous aligned data")
    parser.add_argument("--csv", type=Path, help="Export all split scores and overall paired comparisons")
    args = parser.parse_args()
    if not __debug__:
        raise ValueError("Validation checks required")
    if args.qamc_only:
        qamc_only((args.exports or tw.HERE) / "ds_full_QAMC.json")
        raise SystemExit(0)
    data = join(args.exports) if args.exports else tw.read(tw.HERE / "ds_full_scores.json")
    qamc = json.loads(((args.exports or tw.HERE) / "ds_full_QAMC.json").read_bytes())["rows"]
    assert [row[:2] + row[-1] for row in data] == qamc
    summary = summarize(data)
    if args.csv:
        export_table(summary, args.csv)
    change = compare_controller(data)
    print("QAMC vs fixed Qwen upstream with same final writer", change["QAMC"])
    if args.save:
        args.save.write_text(json.dumps(data, separators=(",",":"))+"\n", encoding="utf8")
        assert tw.read(args.save) == data
