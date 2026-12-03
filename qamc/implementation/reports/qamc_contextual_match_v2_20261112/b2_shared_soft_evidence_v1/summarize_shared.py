"""Compute common-track pairs and missingness bounds on all allocations."""
import json
from pathlib import Path
from collections import Counter

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]/'runs'/HERE.parent.name
def read(p):return json.loads(p.read_bytes())

def main():
    runs=ROOT/HERE.name
    cards=read(ROOT/'b2_direct_packet_v1/private/FROZEN.json')['cards']
    old=read(ROOT/'b2_packet_writer_cross_v1/private/SETTLED.json')['rows']
    rows={r['uid']:{'BASE':r} for r in old if r['arm']=='QS'}
    changed=read(runs/'private/SETTLED.json')
    assert changed['freeze']==read(HERE/'REGISTRATION.json')['freeze']
    for r in changed['rows']:rows[r['uid']][r['arm']]=r
    triggers=[u for u,v in rows.items() if 'SHARED' in v]
    differs=[u for u in triggers if rows[u]['SHARED']['writer']!=rows[u]['COUNT']['writer']]
    for u in rows:
        for a in ('COUNT','SHARED'):
            rows[u].setdefault(a,rows[u]['BASE'])
    tracks=('DetailedJudge','Figure14Judge')
    def table(us):
        complete=[u for u in us if all(rows[u][a]['scores'].get(t) for a in rows[u] for t in tracks)]
        data={}
        for a in ('BASE','SHARED','COUNT'):
            scores=[rows[u][a]['scores'] for u in complete]
            data[a]={'matched':[sum(s[t]['matched'] for s in scores) for t in tracks],
                     'exact':sum(all(s[t]['exact'] for t in tracks) for s in scores)}
            for metric in ('OPB','UPB','FM'):
                valid=[u for u in complete if all(metric in r['scores'][tracks[0]]['metrics'] for r in rows[u].values())]
                data[a][metric]=[sum(rows[u][a]['scores'][tracks[0]]['metrics'][metric] for u in valid),len(valid)]
        return {'allocated':len(us),'common':len(complete),'positions':sum(cards[u]['positions'] for u in complete),'methods':data}
    out={'all':table(rows),'trigger':table(triggers),'distinct':table(differs),'bounds':{},'requests':{}}
    for other in ('BASE','COUNT'):
        for t in tracks:
            lo=hi=0
            for u in triggers:
                a,b=rows[u]['SHARED'],rows[u][other]
                if a['writer']==b['writer']:continue
                def bound(r):
                    v=r['scores'].get(t)
                    return [v['matched']]*2 if v else [0,cards[u]['positions']]
                x,y=bound(a),bound(b)
                lo+=x[0]-y[1];hi+=x[1]-y[0]
            out['bounds'][other+'/'+t]=[lo,hi]
    for s in ('Writer',*tracks):
        rr=[read(p) for p in (runs/s/'visible').glob('*/record.json')]
        out['requests'][s]={'states':dict(Counter(r['status'] for r in rr)),'tokens':sum((r.get('usage') or {}).get('total_tokens',0) for r in rr),'missing_usage':sum((r.get('usage') or {}).get('total_tokens') is None for r in rr)}
    print(json.dumps(out,indent=2,sort_keys=True))
if __name__=='__main__':main()
