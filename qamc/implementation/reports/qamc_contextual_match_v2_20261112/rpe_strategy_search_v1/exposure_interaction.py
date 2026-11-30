"""Separate scored effects of actual exposure and generation instructions."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from summarize_pilot import TRACKS, match


HERE = Path(__file__).resolve().parent
CROSSOVER = HERE.parent/"rpe_generation_contract_crossover_v1"
COVERAGE = HERE.parent/"rpe_figure17_coverage_v1"
LEGACY = {"DetailedJudge":"detail", "Figure14Judge":"figure"}
CELLS = ("common/empty","common/full","figure17/empty","figure17/full")
ARMS = ("COMMON","FIGURE17")


def value(row, track, cell):
    c,p = cell.split("/")
    record = row["contracts"][c][p]
    if record["status"]!="OK":
        return None
    return match({track:record[LEGACY[track]]},row["positions"],track)


def effects(a,b,c,d):
    return {"exposure_common":b-a, "exposure_figure17":d-c,
            "generator_off":c-a, "generator_on":d-b, "interaction":d-c-b+a}


def factorial(rows):
    by_track = {}
    for track in TRACKS:
        allocation = [(r,[value(r,track,c) for c in CELLS]) for r in rows]
        both = [(r,v) for r,v in allocation if None not in v and
                all(value(r,other,c) is not None for c in CELLS for other in TRACKS)]
        strata = {}
        for label in ("all","A","B","C"):
            eligible = [(r,v) for r,v in allocation if label=="all" or r["stratum"]==label]
            strict = [(r,v) for r,v in both if label=="all" or r["stratum"]==label]
            totals = [sum(v[i] for _,v in strict) for i in range(4)]
            observed = effects(*totals)
            deltas = defaultdict(Counter)
            for r,scores in strict:
                deltas[r["group"]].update(effects(*scores))
            signs = {name:dict(Counter("positive" if g[name]>0 else "negative" if g[name]<0 else "zero"
                                       for g in deltas.values())) for name in observed}
            allocated_bounds = Counter()
            for r,v in eligible:
                lo = [0 if s is None else s for s in v]
                hi = [r["positions"] if s is None else s for s in v]
                allocated_bounds["interaction_lower"] += lo[3]-hi[2]-hi[1]+lo[0]
                allocated_bounds["interaction_upper"] += hi[3]-lo[2]-lo[1]+hi[0]
            strata[label] = dict(allocated=len(eligible),common=len(strict),groups=len(deltas),
                                 positions=sum(r["positions"] for r,_ in strict),
                                 matches=dict(zip(CELLS,totals)),contrasts=observed,
                                 group_signs=signs,interaction_bounds=allocated_bounds)
        by_track[track] = strata
    return by_track


def no_history(rows):
    """A configured no-history answer cannot be influenced by a supplied history."""
    result = {}
    for track in TRACKS:
        field = "OPB" if track==TRACKS[0] else "FB"
        for band in ("all","A","B","C"):
            allocated = [r for r in rows if not r["history_open"] and (band=="all" or r["stratum"]==band)]
            common = []
            for row in allocated:
                vals = []
                for arm in ARMS:
                    grades = row["methods"][arm]["scores"]
                    seen = grades.get(track,{})
                    severity = seen.get(field) if field=="OPB" else seen.get("severity",{}).get(field)
                    n = match(grades,row["positions"],track)
                    if n is None or type(severity) not in (int,float):
                        break
                    vals.append((severity,n))
                if len(vals)==len(ARMS):
                    common.append((row,*vals))
            flags = Counter((a[0]>0,b[0]>0) for _,a,b in common)
            result.setdefault(track,{})[band] = dict(
                field=field,allocated=len(allocated),common=len(common),
                groups=len({r["group"] for r,*_ in common}),
                positions=sum(r["positions"] for r,*_ in common),
                matches={ARMS[0]:sum(a[1] for _,a,_ in common),ARMS[1]:sum(b[1] for _,_,b in common)},
                positive={ARMS[0]:sum(a[0]>0 for _,a,_ in common),ARMS[1]:sum(b[0]>0 for _,_,b in common)},
                paired_flag_pattern={f"{int(a)}{int(b)}":flags[a,b] for a in (False,True) for b in (False,True)},
            )
    return result


def main():
    read=lambda p:json.loads(p.read_bytes())
    first = read(CROSSOVER/"RESULTS.json")["rows"]
    waves = [r for i in (1,2,3) for r in read(COVERAGE/f"WAVE{i}.json")["rows"]]
    assert len(first)==len({r["uid"] for r in first})==96
    assert len(waves)==len({r["uid"] for r in waves})==178
    assert not ({r["uid"] for r in first}&{r["uid"] for r in waves})
    result = dict(crossover_factorial=factorial(first),coverage_closed=no_history(waves),
                  new_requests=0, independent_confirmation=False)
    (HERE/"EXPOSURE_INTERACTION.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")


if __name__=="__main__":
    main()
