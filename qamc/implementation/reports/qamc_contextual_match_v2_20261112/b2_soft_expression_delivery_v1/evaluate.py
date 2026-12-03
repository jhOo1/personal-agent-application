"""Summarize paired native outcomes; keep allocated denominators and shared missingness."""
from collections import Counter
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]/'runs'/HERE.parent.name
RUN = ROOT/HERE.name
TRACKS = ('DetailedJudge','Figure14Judge')
ARMS = ('COMPACT','TARGET','COUNT')

def read(path):
    return json.loads(path.read_bytes())

def main():
    pin = read(RUN/'private/FROZEN.json')
    settled = read(RUN/'private/SETTLED.json')
    assert settled['freeze']==read(HERE/'REGISTRATION.json')['freeze']
    original = read(ROOT/'b2_packet_writer_cross_v1_deployment/private/SETTLED.json')['scores']
    cards = read(ROOT/'b2_direct_packet_v1/private/FROZEN.json')['cards']
    uids=sorted(original)
    changes=settled['scores']
    assert len(uids)==151
    marks={}
    for u in uids:
        compact=original[u]['candidate']
        marks[u]={'COMPACT':compact,**{m:changes[u][m] if u in changes else compact for m in ARMS[1:]}}
    wires={(u,m):h for u,m,h in pin['grid']}
    def table(pool):
        common=[u for u in pool if all(marks[u][m].get(t) is not None for t in TRACKS for m in ARMS)]
        result={'allocated':len(pool),'rows':len(common),'positions':sum(cards[u]['positions'] for u in common),
                'groups':len({cards[u]['group'] for u in common}), 'methods':{}}
        for m in ARMS:
            cell={'match':[sum(marks[u][m][t]['matched'] for u in common) for t in TRACKS],
                  'joint_exact':sum(all(marks[u][m][t]['exact'] for t in TRACKS) for u in common),
                  'severity':{}}
            for t,name in [(TRACKS[0],'OPB'),(TRACKS[0],'UPB'),(TRACKS[0],'FM'),(TRACKS[1],'LF')]:
                ok=[u for u in common if all(name in marks[u][arm][t]['metrics'] for arm in ARMS)]
                cell['severity'][name]=[sum(marks[u][m][t]['metrics'][name] for u in ok),len(ok)]
            result['methods'][m]=cell
        return result
    common=[u for u in uids if all(marks[u][m].get(t) is not None for t in TRACKS for m in ARMS)]
    pairs=[(u,v) for u in uids if cards[u]['stratum']=='all_A' for v in uids if cards[v]['stratum']!='all_A'
           and cards[u]['task']==cards[v]['task'] and cards[u]['sources']!=cards[v]['sources']]
    common_pairs=[p for p in pairs if all(u in common for u in p)]
    result={'all':table(uids),'trigger':table(changes),'different':table([u for u in changes if wires[u,'TARGET']!=wires[u,'COUNT']]),
            'by_stratum':{s:table([u for u in uids if cards[u]['stratum']==s]) for s in sorted({cards[u]['stratum'] for u in uids})},
            'joint_pairs':{'common':len(common_pairs),'assigned':len(pairs),
                           'success':{m:sum(all(marks[u][m][t]['exact'] for u in p for t in TRACKS) for p in common_pairs) for m in ARMS}},
            'target_bounds':{},'transport':{}}
    for ref in ('COMPACT','COUNT'):
        result['target_bounds'][ref]={}
        for t in TRACKS:
            lo=hi=0
            for u in changes:
                if ref=='COUNT' and wires[u,'TARGET']==wires[u,ref]:
                    continue
                def bounds(m):
                    v=marks[u][m].get(t)
                    return (0,cards[u]['positions']) if v is None else (v['matched'],v['matched'])
                b,a=bounds(ref),bounds('TARGET')
                lo+=a[0]-b[1];hi+=a[1]-b[0]
            result['target_bounds'][ref][t]=[lo,hi]
    for tag in ('Writer',*TRACKS):
        states=Counter()
        tokens=unknown=0
        for path in (RUN/tag/'visible').glob('*/record.json'):
            rec=read(path)
            states[rec['status']]+=1
            total=(rec.get('usage') or {}).get('total_tokens')
            if total is None:
                unknown+=1
            else:
                tokens+=total
        result['transport'][tag]={'status':states,'usage_reported':tokens,'usage_missing':unknown}
    print(json.dumps(result,indent=2,sort_keys=True))

if __name__=='__main__':
    main()
