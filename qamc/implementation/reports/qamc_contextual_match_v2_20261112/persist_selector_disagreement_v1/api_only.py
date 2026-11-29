"""API-only two-vote exposure: same earlier-draw answers and exact scoring wires."""
import json
from collections import Counter, defaultdict
from pathlib import Path
import importlib.util
from check_exposure_fr3 import prepare, judge_wire, sha

HERE = Path(__file__).resolve().parent
RUN = HERE.parents[2] / 'runs' / HERE.parent.name
spec = importlib.util.spec_from_file_location('scoring',HERE.parent/'persist_breadth_live_competition_v1/summarize.py')
scoring=importlib.util.module_from_spec(spec)
spec.loader.exec_module(scoring)


def read(p):
    return json.loads(p.read_bytes())


def main():
    cases, inputs, _, judge, bounds = prepare()
    grade = judge_wire(cases, inputs, judge, bounds)
    earlier=read(RUN/'persist_exposure_fr3_v1/RESULTS.json')['rows']
    later=read(HERE.parent/'persist_breadth_live_competition_v1/RESULTS.json')['rows']
    secondary={(r['uid'],r['draw']):r for r in later if r['arm']=='SELECTED'}
    bridge=read(RUN/'persist_selected_crossjudge_fr3_v1/private/RESULTS.json')['rows']
    by_key={(r['uid'],r['repeat'],r['arm']):r for r in bridge}
    assert len(earlier)==len(secondary)==111 and len(by_key)==len(bridge)==222
    grouped=defaultdict(dict)
    switched=Counter()
    for row in earlier:
        u,d,t=row['uid'],row['repeat'],row['track']
        newer=secondary[u,d]
        assert newer['track']==t
        primary=(row['exposure'] or {}).get('count')
        use_empty=primary is not None and primary>0 and newer['shown']==0
        switched[t]+=use_empty
        known={}
        for a in ('SELECTED','RUBRIC'):
            cell=row['methods'][a]
            record=by_key[u,d,a]
            digest=(cell['judge'] or {}).get('request_sha256')
            if record['qwen'] is not None:
                original=grade(u,cell['actor']['answer'])
                assert digest==sha(original)
                assert record['wire']==sha(dict(original,model='qwen3.8-flash',max_tokens=8192))
                assert digest not in known or known[digest]==record['qwen']
                known[digest]=record['qwen']
        cards=grouped[u,t]
        for a in ('SELECTED','EMPTY'):
            cell=row['methods'][a]
            actor=cell['actor'] or {}
            judge=cell['judge'] or {}
            cards[a,d]=dict(wire_sha256=actor.get('request_sha256'),answer_sha256=None,
                            GPT=cell['score']['rating'] if cell['score'] else None,
                            Qwen=known.get(judge.get('request_sha256')))
        cards['RULE',d]=cards['EMPTY' if use_empty else 'SELECTED',d]
    totals, paired=defaultdict(Counter),defaultdict(Counter)
    changed=[]
    for (u,t),cards in sorted(grouped.items()):
        for j in scoring.JUDGES:
            for k in ((2,3) if t==scoring.BU else (3,)):
                frame=f'{t}/{j}/{k}'
                endpoints={}
                for a in ('SELECTED','EMPTY','RULE'):
                    scores=[cards[a,d][j] for d in range(1,scoring.track_size(t)+1)]
                    v=scoring.passes(t,scores,k)
                    endpoints[a]=v
                    totals[frame+'/'+a][{0:'fail',1:'pass',None:'unknown'}[v]]+=1
                for a in ('SELECTED','EMPTY'):
                    x,y=endpoints['RULE'],endpoints[a]
                    c=paired[frame+'/'+a]
                    lo,hi=scoring.bounds(cards,t,j,'RULE',a,k)
                    c.update(low=lo,high=hi)
                    c['unknown' if None in (x,y) else 'tie' if x==y else 'win' if x else 'loss']+=1
                    if a=='SELECTED' and None not in (x,y) and x!=y:
                        changed.append([u.split('/')[-1][:8],frame,x-y])
    return dict(changed_positions=switched,roots=len(grouped),new_calls=0,
                changed_root_decisions=changed,outcomes=totals,paired=paired)


if __name__=='__main__':
    print(json.dumps(main(),sort_keys=True,indent=2))
