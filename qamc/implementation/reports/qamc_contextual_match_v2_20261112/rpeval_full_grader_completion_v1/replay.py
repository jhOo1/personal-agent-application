"""Recompute eight common-panel metrics from anonymous fixed-answer grades."""
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
METRICS = ("Micro", "Macro", "Judge", "FB", "UPB", "RII", "LF", "VG")
ARMS = ("QAMC", "RP", "DES2GEN_FULL", "MEMADAPTER", "MEMGATE")


def verify():
    rows = json.loads((HERE / "ANONYMOUS_GRADES.json").read_text())
    report = json.loads((HERE / "RESULTS.json").read_text())
    assert len(rows) == report["assigned_tasks"] == 34
    assert sum(r["positions"] for r in rows) == report["positions"] == 170
    assert report["writer_calls"] == 0
    for judge, study in report["models"].items():
        for row in rows:
            assert set(row[judge]) == set(ARMS)
            for grade in row[judge].values():
                assert set(grade) == set(METRICS)
                if grade["Micro"] is not None:
                    assert 0 <= grade["Micro"] <= row["positions"]
                    assert grade["Macro"] == int(grade["Micro"] == row["positions"])
                assert all(v is None or (type(v) is int and 0 <= v <= 5)
                           for k,v in grade.items() if k not in ("Micro", "Macro"))
        for metric in METRICS:
            valid = [r for r in rows if all(r[judge][a][metric] is not None for a in ARMS)]
            den = sum(r["positions"] for r in valid) if metric == "Micro" else len(valid)
            assert study["fieldwise"][metric] == dict(tasks=len(valid), denominator=den,
                totals={a:sum(r[judge][a][metric] for r in valid) for a in ARMS})
    return report


if __name__ == "__main__":
    verify()
    print("Reproduced eight metrics for both grading models from anonymous paired grades.")
