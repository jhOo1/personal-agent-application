"""Offline paired report for end-to-end DeepSeek RPEval. No text or keys in the export."""
from argparse import ArgumentParser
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


def compare_controller(rows):
    old = tw.read(tw.HERE / "two_writer_scores.json")
    tw.validate(old)
    delta = {}
    for m, method in enumerate(tw.METHODS):
        data = [[*r[:2], prev[m+2][2:], r[m+2]] for prev,r in zip(old,rows,strict=True)]
        delta[method] = {name: tw.effect(data, 0, j) for j, name in enumerate(CELLS)}
    return delta


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("exports", type=Path, help="Folder with five offline replay exports")
    parser.add_argument("--save", type=Path, help="Save anonymous aligned data")
    args = parser.parse_args()
    if not __debug__:
        raise ValueError("Validation checks required")
    data = join(args.exports)
    summary = summarize(data)
    change = compare_controller(data)
    print("QAMC vs fixed Qwen upstream with same final writer", change["QAMC"])
    if args.save:
        args.save.write_text(json.dumps(data, separators=(",",":"))+"\n", encoding="utf8")
        assert tw.read(args.save) == data
