"""Compare the initial strategy diagnostic to exact archived control scores."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
TRACKS = ("DetailedJudge", "Figure14Judge")
CONTROLS = ("COMMON", "FIGURE17")


def key(uid):
    encoded = json.dumps([HERE.name, uid], ensure_ascii=False, separators=(",", ":"))
    return sha256(encoded.encode()).hexdigest()


def match(scores, n, track):
    grade = scores.get(track) or {}
    if grade.get("status") != "OK":
        return None
    value = grade.get("match") if track == TRACKS[0] else grade
    if not value:
        return None
    matched = value["matched"]
    if value["positions"] != n or type(matched) is not int or not 0 <= matched <= n:
        raise ValueError("Invalid Match count or denominator")
    return matched


def compare(rows, lookup, track, control):
    available = [
        (r, match(r["scores"], r["positions"], track),
         match(lookup.get(r["task_sha256"], {}).get("methods", {}).get(control, {}).get("scores", {}),
               r["positions"], track))
        for r in rows
    ]
    pairs = [(r, a, b) for r, a, b in available if a is not None and b is not None]
    allocated_lo = sum((a if a is not None else 0) -
                       (b if b is not None else r["positions"]) for r,a,b in available)
    allocated_hi = sum((a if a is not None else r["positions"]) -
                       (b if b is not None else 0) for r,a,b in available)
    return dict(allocated=len(rows), common=len(pairs), positions=sum(r["positions"] for r,_,_ in pairs),
                strategy=sum(a for _,a,_ in pairs), control=sum(b for _,_,b in pairs),
                wins=sum(a>b for _,a,b in pairs), losses=sum(a<b for _,a,b in pairs),
                missing_strategy=sum(a is None for _,a,_ in available),
                missing_control=sum(b is None for _,_,b in available),
                allocated_delta_bounds=[allocated_lo, allocated_hi])


def summarize(pilot, control_rows):
    controls = {key(r["uid"]): r for r in control_rows}
    if len(controls) != len(control_rows):
        raise ValueError("Duplicated control UID")
    groups = defaultdict(list)
    for r in pilot["rows"]:
        k = r["task_sha256"]
        if k in controls:
            c = controls[k]
            for field in ("positions", "stratum", "history_open"):
                if r[field] != c[field]:
                    raise ValueError(f"Control mismatch in {field}")
        groups[r["strategy"]].append(r)
    panel = [{r["task_sha256"] for r in cells} for cells in groups.values()]
    if not panel or any(rows != panel[0] for rows in panel):
        raise ValueError("Pilot assignment mismatch")
    if any(len(rows) != len(panel[0]) for rows in groups.values()):
        raise ValueError("Duplicate strategy assignment")
    return dict(control_waves_tasks=len(control_rows), tasks=len(panel[0]),
                physical_calls=pilot["physical_calls"], known_tokens=pilot["known_tokens"],
                strategy_count=len(panel), assigned_strata={
                    label: sum(r["stratum"]==label for r in next(iter(groups.values()))) for label in "ABC"},
                comparisons={name:{t:{c:compare(rows, controls,t,c) for c in CONTROLS} for t in TRACKS}
                             for name,rows in groups.items()},
                status="diagnostic_only")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--coverage", type=Path, default=HERE.parent/"rpe_figure17_coverage_v1")
    p.add_argument("--pilot", type=Path, default=HERE/"PILOT.json")
    p.add_argument("--output", type=Path, default=HERE/"PILOT_PAIRED.json")
    opts = p.parse_args()
    observed = [r for f in sorted(opts.coverage.glob("WAVE[1-3].json"))
                for r in json.loads(f.read_bytes())["rows"]]
    result = summarize(json.loads(opts.pilot.read_bytes()),observed)
    opts.output.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
