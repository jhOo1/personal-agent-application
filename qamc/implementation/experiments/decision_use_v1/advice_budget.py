"""Complete the fixed one-call rewrite counterfactual for the 82 unselected cases.
RPEval labels are used in grading only. Same writer, paired per-question budget.
"""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from unittest.mock import patch

from ds_writer_inputs import configure
import two_writer_report as tw

NAME = "advice-budget-1"
ROOT = Path(__file__).resolve().parent


def prepare(args):
    import selected_direct as sel
    from ds_full_run import roster
    _, panel, _, refs = roster(args.out.parents[1])
    scores = tw.read(ROOT/"two_writer_scores.json")
    metadata = sel.load("priority")
    selected = sel.load("selected_direct")["rows"]
    raw = sel.priority.complete.reconstruct(sel.load("profile_completion"))
    original = {r["label"]:r for r in raw}
    jobs, groups = {}, {}
    for key,row in zip(sorted(refs),scores,strict=True):
        assert list(refs[key][:2]) == row[:2]
        if key not in metadata or metadata[key]["order"] not in ("BAC","BCA"):
            continue
        task,history,ref = panel[key]
        assert len(history) == 1 and metadata[key]["action"] == "NATIVE_EMPTY"
        chosen = metadata[key]["order"] == "BCA"
        assert chosen == (key in selected)
        before = original[key]
        wave = before["wave"]
        name = {"completion":"bounded-history-panel-v1","frontier":sel.trial.previous.prior.NAME,
                "exception":sel.trial.previous.NAME}[wave]
        old = json.loads((args.out/name/(key+".json")).read_bytes())
        assert old["policy"] == sel.FINGERPRINT and old["scores"]["v41"] == before["scores"]["v41"]
        digest = old["answers"][0 if wave=="completion" else "v41"]
        original_score = old["scores"]["v41"]
        req = sel.profile_pairs.direct_requests(task,history)["direct_decisive"]
        if chosen:
            assert selected[key]["request"] == sel.fill.sha(req)
            current = selected[key]["grade"]
        else:
            current = original_score
            jobs[key] = (req,ref,digest,original_score)
        assert row[-1][0][1] == current["Macro"]
        groups[key] = [row[0],len(history[0]["text"]),int(chosen),original_score["Macro"],
                       current["Macro"] if chosen else None]
    assert len(jobs)==82 and len(groups)==124
    return jobs, groups


def budget(groups):
    byq = defaultdict(list)
    for question,length,selected,old,new in groups:
        assert new in (0,1) and old in (0,1)
        byq[question].append((length,selected,new-old))
    totals = Counter()
    diffs = []
    for rows in byq.values():
        k = sum(c for _,c,_ in rows)
        totals["rewrites"] += k
        rank = sum(c*g for _,c,g in rows)
        uniform = k*sum(g for _,_,g in rows)/len(rows)
        longest = 0
        if k:
            cut = sorted((n for n,_,_ in rows),reverse=True)[k-1]
            frac = (k-sum(n>cut for n,_,_ in rows))/sum(n==cut for n,_,_ in rows)
            longest = sum(g*(1 if n>cut else frac if n==cut else 0) for n,_,g in rows)
        totals["both"] += int(0<k<len(rows))
        for name,x in zip(("rank","uniform","longest","all"),(rank,uniform,longest,sum(g for _,_,g in rows))):
            totals[name] += x
        diffs.append(rank-longest)
    assert totals["rewrites"] == 42 and totals["rank"] == 26
    totals["questions"] = len(byq)
    # A pooled budget can move writes between questions. Within-question matching cannot.
    k = totals["rewrites"]
    cut = sorted((l for _,l,*_ in groups), reverse=True)[k-1]
    ties = sum(l==cut for _,l,*_ in groups)
    weight = (k-sum(l>cut for _,l,*_ in groups))/ties
    totals["pooled_longest"] = sum((n-o)*(1 if size>cut else weight if size==cut else 0)
                                   for _,size,_,o,n in groups)
    totals["pooled_uniform"] = round(k*totals["all"]/len(groups),4)
    for chosen,label in ((1,"selected"),(0,"other")):
        flips = Counter(n-o for _,_,s,o,n in groups if s==chosen)
        totals[label+"_wins"],totals[label+"_losses"] = flips[1],flips[-1]
    vals=diffs+[0.]*(185-len(diffs))
    rng=Random(20261217)
    boot=sorted(sum(rng.choices(vals,k=185))/6 for _ in range(10000))
    totals["interval_pp"]=[round(boot[i],3) for i in (250,9750)]
    return dict(totals)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("private",type=Path)
    m = p.add_mutually_exclusive_group()
    m.add_argument("--live",action="store_true")
    m.add_argument("--replay",action="store_true")
    opts = p.parse_args()
    args = configure(opts.private.resolve())
    args.live, args.replay, args.expected_slots = opts.live,opts.replay,5
    cases, groups = prepare(args)
    import selected_direct as s
    import note_run
    assert s.fill.ACTIVE=="qwen3.8-flash-next"
    class Dispatch(note_run.Dispatch):
        def __init__(self, folder, *, rpm, per_key):
            super().__init__(folder,rpm=20,per_key=12,fifth_api_key=None)
            assert len(self.request_counts)==5 and self.ceiling<=12
        def load_stage(self, name, workers):
            super().load_stage(name,60)
            print("5 slots, up to 12 each, 20 RPM each, 60 workers",flush=True)
            return 60
    lock=s.fill.sha([NAME,s.fill.ACTIVE,*[sha256(Path(f).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                                          for f in (s.__file__,s.advice.__file__,s.profile_pairs.__file__)]])
    stamps={k:s.fill.sha([lock,k,v]) for k,v in cases.items()}
    print("Cases",len(groups),"fixed",len(groups)-len(stamps),"new",len(stamps),flush=True)
    with patch.object(s.b,"Dispatch",Dispatch):
        s.run_jobs(args,NAME,stamps,lambda c,k:s.execute(c,k,cases[k],args.assets))
    if not opts.replay:
        return
    for k,stamp in stamps.items():
        row=json.loads((args.out/NAME/(k+".json")).read_bytes())
        assert row["policy"]==s.FINGERPRINT and row["input"]==stamp
        groups[k][-1]=row["grade"]["Macro"]
    result=budget(list(groups.values()))
    print(result)
    export=dict(fields=["cluster","characters","selected","initial","rewrite"],
                rows=list(groups.values()),totals=result)
    (ROOT/"advice_budget.json").write_text(json.dumps(export,separators=(",",":"))+"\n",encoding="utf8")


if __name__=="__main__":
    main()
