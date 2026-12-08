"""Recompute the registered same-task comparisons from anonymous score rows."""

import argparse
from collections import Counter
import json
from pathlib import Path


def summarize(rows, track):
    assigned_positions = 0
    bounds = [0, 0]
    complete = Counter()
    strata = {}
    for row in rows:
        n = row["positions"]
        qamc, rp = row["scores"][track]
        assert type(n) is int and 0 < n
        assert all(m is None or type(m) is int and 0 <= m <= n for m in (qamc, rp))
        assigned_positions += n
        bounds[0] += (qamc if qamc is not None else 0) - (rp if rp is not None else n)
        bounds[1] += (qamc if qamc is not None else n) - (rp if rp is not None else 0)
        if qamc is None or rp is None:
            complete.update(missing_qamc=qamc is None, missing_rp=rp is None)
            continue
        paired = dict(tasks=1, positions=n, qamc=qamc, rp=rp,
                      full_qamc=qamc == n, full_rp=rp == n,
                      wins=qamc > rp, ties=qamc == rp, losses=qamc < rp)
        complete.update(paired)
        strata.setdefault(row["stratum"], Counter()).update(paired)
    return dict(assigned_tasks=len(rows), assigned_positions=assigned_positions,
                complete=complete, by_stratum=strata, difference_bounds=bounds)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result", nargs="?", type=Path,
                        default=Path(__file__).with_name("RESULT.json"))
    data = json.loads(parser.parse_args().result.read_bytes())
    rows = data["rows"]
    results = {track: summarize(rows, track) for track in ("DetailedJudge", "Figure14Judge")}
    reproducible = all(r["complete"]["qamc"] > r["complete"]["rp"]
                       and r["difference_bounds"][0] > 0 for r in results.values())
    common = [row for row in rows
              if "archive_detailed" in row
              and None not in row["archive_detailed"]
              and None not in row["scores"]["DetailedJudge"]]
    same_rows = dict(
        tasks=len(common), positions=sum(row["positions"] for row in common),
        archived=[sum(row["archive_detailed"][i] for row in common) for i in range(2)],
        fresh=[sum(row["scores"]["DetailedJudge"][i] for row in common) for i in range(2)],
    )
    print(json.dumps(dict(tracks=results, detailed_matched_to_archive=same_rows,
                          preregistered_direction_passed=reproducible), indent=2))
