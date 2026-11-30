"""Join Figure 17 with unchanged references and keep all comparison denominators."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path


HERE = Path(__file__).resolve().parent
PARENT = HERE.parent/"rpe_figure17_coverage_v1"
TRACKS = ("DetailedJudge","Figure14Judge")
REFS = ("IPE_C","RPR_PAPER_FULL","MEMADAPTER_FULL","DES2GEN_FULL")
METHODS = ("COMMON","FIGURE17",*REFS)
interval = run_path(str(PARENT/"summarize.py"))["source_interval"]


def valid(value,n):
    return value if type(value) is int and 0<=value<=n else None


def scores(wave_refs,wave_actor):
    old = {r["uid"]:r for r in wave_refs["rows"]}
    new = {r["uid"]:r for r in wave_actor["rows"]}
    if len(old)!=len(wave_refs["rows"]) or len(new)!=len(wave_actor["rows"]):
        raise ValueError("Repeated task within one wave")
    if wave_refs["wave"]!=wave_actor["wave"] or old.keys()!=new.keys():
        raise ValueError("The two waves use different task rosters")
    for uid,row in new.items():
        ref = old[uid]
        for k in ("uid","group","stratum","positions"):
            if row[k]!=ref[k]:
                raise ValueError("Comparison coordinates differ")
        n = row["positions"]
        data = {k:{} for k in TRACKS}
        for m in METHODS:
            if m in REFS:
                archived = ref["methods"][m]
                d = (archived["archived_detailed"] or {}).get("matched")
                f = archived.get("figure14") or {}
                if d != row["old_detailed"][m]:
                    raise ValueError("Archived Detailed score drift")
            else:
                result = row["methods"][m]["scores"]
                d = result.get(TRACKS[0]) or {}
                d = (d.get("match") or {}).get("matched") if d.get("status")=="OK" else None
                f = result.get(TRACKS[1]) or {}
            data[TRACKS[0]][m] = valid(d,n)
            if f.get("status")=="OK" and f["positions"]!=n:
                raise ValueError("Wrong Figure 14 denominator")
            data[TRACKS[1]][m] = valid(f.get("matched"),n) if f.get("status")=="OK" else None
        yield dict(uid=uid,group=row["group"],stratum=row["stratum"],positions=n,
                   history_open=row["history_open"],ratings=data)


def pair(rows,track,baseline):
    allocation = [(r,r["ratings"][track][baseline],r["ratings"][track]["FIGURE17"]) for r in rows]
    common = [(r,a,b) for r,a,b in allocation if a is not None and b is not None]
    bounds = [
        sum((b if b is not None else 0)-(a if a is not None else r["positions"]) for r,a,b in allocation),
        sum((b if b is not None else r["positions"])-(a if a is not None else 0) for r,a,b in allocation),
    ]
    return dict(tasks=len(common),positions=sum(r["positions"] for r,_,_ in common),
                groups=len({r["group"] for r,_,_ in common}),archival_or_common=sum(a for _,a,_ in common),
                figure17=sum(b for _,_,b in common),wins=sum(b>a for _,a,b in common),
                losses=sum(b<a for _,a,b in common),ties=sum(b==a for _,a,b in common),bounds=bounds,
                missing_figure17=sum(b is None for _,_,b in allocation),missing_reference=sum(a is None for _,a,_ in allocation),
                group_delta_interval_pp=interval(common))


def strict(rows,tracks):
    common = [r for r in rows if all(r["ratings"][t][m] is not None for t in tracks for m in METHODS)]
    return dict(tasks=len(common),positions=sum(r["positions"] for r in common),
                groups=len({r["group"] for r in common}),
                counts={t:{m:sum(r["ratings"][t][m] for r in common) for m in METHODS} for t in tracks})


def compare(actor_waves,reference_waves):
    shared = sorted(actor_waves.keys() & reference_waves.keys())
    cases = [r for w in shared for r in scores(reference_waves[w],actor_waves[w])]
    assert len(cases)==len({r["uid"] for r in cases})
    strata = {"all":cases,
              "open":[r for r in cases if r["history_open"]],
              "closed":[r for r in cases if not r["history_open"]],
              **{x:[r for r in cases if r["stratum"]==x] for x in "ABC"}}
    return dict(waves=shared,allocated_in_join=len(cases),allocation_positions=sum(r["positions"] for r in cases),
                allocation_strata=Counter(r["stratum"] for r in cases),
                pairwise={x:{t:{m:pair(rs,t,m) for m in METHODS if m!="FIGURE17"} for t in TRACKS}
                          for x,rs in strata.items()},
                common_methods={x:{**{t:strict(rs,(t,)) for t in TRACKS},"dual":strict(rs,TRACKS)}
                                for x,rs in strata.items()})


def read_waves(root):
    return {r["wave"]:r for p in root.glob("WAVE[1-3].json") if (r:=json.loads(p.read_bytes()))}


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--generation",type=Path,default=PARENT)
    cli.add_argument("--reference",type=Path,default=HERE)
    cli.add_argument("--output",type=Path,default=HERE/"MATCHED.json")
    opts = cli.parse_args()
    opts.output.write_text(json.dumps(compare(read_waves(opts.generation),read_waves(opts.reference)),
                                      sort_keys=True,indent=2)+"\n")
