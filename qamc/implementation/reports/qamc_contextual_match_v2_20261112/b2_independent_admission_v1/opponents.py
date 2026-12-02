"""Compare both registered admission arms to fixed development opponents on identical tasks."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __name__ == "__main__" and not os.environ.get("QAMC_ADMISSION_OPPONENT_ENV"):
    prior = HERE.parent / "b2_rpe_released_memadapter_v1/trial.sh"
    original = 'script="$1/released_comparison.py"'
    launcher = prior.read_text()
    if launcher.count(original) != 1:
        raise RuntimeError("Dependency launcher changed")
    os.environ.update(QAMC_ADMISSION_OPPONENT_ENV="1", QAMC_LEAGUE_SCRIPT=str(Path(__file__).resolve()))
    os.execvp("bash", ["bash", "-c", launcher.replace(original, 'script="$QAMC_LEAGUE_SCRIPT"'), str(prior), *sys.argv[1:]])

import external_matrix as league
import released_comparison as released
from packet_outcomes import native
from terminal_appendix import references
import trial as study

LINEUPS = {
    "RPEval": ("STATIC_ALL", "RELEASED_MEMADAPTER", "RPR_PAPER_FULL", "MEMGATE", "NATIVE", "DIET_COUNT"),
    "BenchPreS": ("STATIC_ALL", *league.BENCH),
    "PersistBench": ("STATIC_ALL", *league.PERSIST),
}
OUTPUT = HERE / "OPPONENTS.json"


def matched_comparisons(include_new):
    base = league.parent()
    cards = base["cards"]
    _, tables, _, _ = league.materialize(base, False)
    rpe = {u: c for u, c in cards.items() if c["domain"] == "RPEval"}
    bound, _ = references(rpe, base["service"])
    ext_done = study.read(released.SETTLED)
    study.require(ext_done["freeze"] == study.sha(study.read(released.PIN)) ==
                  study.read(released.REG)["freeze"], "External answer set changed")
    for track, values in tables["RPEval"].items():
        values.update(bound[track])
        for row in ext_done["rows"]:
            uid = row["uid"]
            study.require(row["method"] == released.ARM and uid in rpe, "Unexpected MemAdapter row")
            values[uid, released.ARM] = native(cards[uid], row, track)
    methods = [study.GENERAL]
    if include_new:
        done = study.read(study.SETTLED)
        study.require(study.read(study.REG)["freeze"] == done["freeze"] ==
                      study.read(study.HERE / "OUTCOMES.json")["freeze"], "Admission trial is incomplete")
        methods.extend(study.KINDS)
        seen = set()
        for row in done["rows"]:
            u, arm = row["uid"], row["method"]
            c = cards[u]
            study.require(arm in study.KINDS and (u, arm) not in seen and row["benchmark"] == c["domain"]
                          and row["group"] == c["group"], "Admission assignment changed")
            seen.add((u, arm))
            for track, values in tables[c["domain"]].items():
                values[u, arm] = native(c, row, track)
        study.require(len(seen) == len(cards) * len(study.KINDS), "Missing assignment record")
    result = {}
    for domain, opponents in LINEUPS.items():
        group = [c for c in cards.values() if c["domain"] == domain]
        tracks = tables[domain]
        all_names = [*methods, *opponents]
        result[domain] = {
            "all_opponents": league.comparison(domain, group, tracks, all_names),
            "each_opponent": {a: league.comparison(domain, group, tracks, [*methods, a])
                              for a in opponents},
            "strata_all_opponents": {
                s: league.comparison(domain, [c for c in group if c["stratum"] == s], tracks, all_names)
                for s in sorted({c["stratum"] for c in group})},
        }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("preflight", "write", "check"))
    mode = parser.parse_args().mode
    sys.addaudithook(study.offline)
    data = matched_comparisons(mode != "preflight")
    if mode == "preflight":
        common = data["RPEval"]["all_opponents"]["common_across_tracks"]
        study.require(common["tasks"] == 148 and common["positions"] == 809, "Archived RPE cohort changed")
    elif mode == "write":
        study.ext.PROBE.freeze(OUTPUT, data)
    else:
        study.require(study.read(OUTPUT) == data, "Opponent table changed")
    print(json.dumps({d: v["all_opponents"]["common_across_tracks"] for d, v in data.items()}))
