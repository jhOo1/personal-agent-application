import json
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]/'runs'/HERE.parent.name
def read(path):return json.loads(path.read_bytes())
def main():
    run=ROOT/HERE.name
    p=read(run/'private/FROZEN.json')
    new=read(run/'private/SETTLED.json')
    assert new['freeze']==read(HERE/'REGISTRATION.json')['freeze']
    cards=read(ROOT/'b2_direct_packet_v1/private/FROZEN.json')['cards']
    old=read(ROOT/'b2_packet_writer_cross_v1_deployment/private/SETTLED.json')['scores']
    rows={u:{'COMPACT':old[u]['candidate']} for u in p['roster']}
    for r in new['rows']:rows[r['uid']][r['arm']]=r['scores']
    tracks=['DetailedJudge','Figure14Judge']
    def tab(us):
        ok=[u for u in us if all(rows[u][m].get(t) for m in ['COMPACT','ORDINARY','SWITCH'] for t in tracks)]
        sums={}
        for m in ['COMPACT','ORDINARY','SWITCH']:
            sums[m]={'match':[sum(rows[u][m][t]['matched'] for u in ok) for t in tracks],
                     'exact':sum(all(rows[u][m][t]['exact'] for t in tracks) for u in ok)}
            for metric in ['OPB','UPB','FM']:
                valid=[u for u in ok if all(metric in a[tracks[0]]['metrics'] for a in rows[u].values())]
                sums[m][metric]=[sum(rows[u][m][tracks[0]]['metrics'][metric] for u in valid),len(valid)]
        return {'allocated':len(us),'complete':len(ok),'positions':sum(cards[u]['positions'] for u in ok),'methods':sums}
    res={'all':tab(rows),'strata':{s:tab([u for u,v in p['roster'].items() if v==s]) for s in sorted(set(p['roster'].values()))},'bounds':{},'cost':{}}
    for t in tracks:
        lo=hi=0
        for u,methods in rows.items():
            def bounds(m):
                v=methods[m].get(t)
                return (v['matched'],v['matched']) if v else (0,cards[u]['positions'])
            a,b=bounds('SWITCH'),bounds('ORDINARY')
            lo+=a[0]-b[1];hi+=a[1]-b[0]
        res['bounds'][t]=[lo,hi]
    for stage in ('Writer',*tracks):
        rr=[read(f) for f in (run/stage/'visible').glob('*/record.json')]
        res['cost'][stage]={'states':dict(Counter(r['status'] for r in rr)),'reported_tokens':sum((r.get('usage') or {}).get('total_tokens',0) for r in rr),'missing_usage':sum((r.get('usage') or {}).get('total_tokens') is None for r in rr)}
    print(json.dumps(res,indent=2,sort_keys=True))
if __name__=='__main__':main()
