"""Score the registered inclusion rule on compact-writer crossover receipts."""
import json
from collections import defaultdict
from subset_policy import choose_packet
from replay import ROOT,read,load_panel

def main():
    archive=ROOT/'b2_packet_writer_cross_v1/private'
    pin=read(archive/'FROZEN.json')
    settled=read(archive/'SETTLED.json')['rows']
    cards,grades,common,diet,_=load_panel()
    pairs=[(u,v) for u in common-diet if cards[u]['stratum']=='all_A' for v in common
           if cards[v]['stratum']!='all_A' and cards[u]['task']==cards[v]['task'] and cards[u]['sources']!=cards[v]['sources']]
    def exact(u,m):
        return grades[u][m]==[cards[u]['positions']]*2
    wins=[p for p in pairs if all(exact(u,'specialist') for u in p) and not all(exact(u,'current') for u in p)]
    responsible={u for p in wins for u in p if not exact(u,'current')}
    donors={ (r['uid'],r['arm']):r for r in settled}
    wires={(u,m):h for u,m,h in pin['grid']}
    tracks=['DetailedJudge','Figure14Judge']
    divisions=defaultdict(list)
    for u in sorted({u for u,m in wires}):
        packets=[]
        for m in ('QS','SS'):
            h=wires[u,m]
            assert donors[u,m]['writer']==h
            wire=pin['bodies'][h]
            if m=='QS':
                reference=wire['messages'][0]
            assert reference==wire['messages'][0]
            packets.append(json.loads(wire['messages'][1]['content']))
        n=choose_packet(*packets)
        w=choose_packet(*packets,prefer_narrow=False)
        group='specialist_subset' if n=='SS' else 'unified_subset' if w=='SS' else 'tie_or_incomparable'
        methods={'unified':'QS','specialist':'SS','narrow':n,'wide':w}
        row={k:donors[u,m]['scores'] for k,m in methods.items()}
        for name in ['all',group]:
            divisions[name].append((u,row))
    results={}
    for name,rows in divisions.items():
        valid=[(u,r) for u,r in rows if all(v.get(t) for v in r.values() for t in tracks)]
        results[name]={'allocated':len(rows),'complete':len(valid),'positions':sum(cards[u]['positions'] for u,r in valid),
            'methods':{m:[sum(r[m][t]['matched'] for u,r in valid) for t in tracks]+
                         [sum(all(r[m][t]['exact'] for t in tracks) for u,r in valid)] for m in rows[0][1]}}
    results['specialist_only_pairs']={'pairs':len(wins),'distinct_responsible_rows':len(responsible),
        'in_crossover':sum((u,'SS') in wires for u in responsible),'by_stratum':{s:sum(cards[u]['stratum']==s for u in responsible) for s in ['contains_C','B_only','all_A']}}
    print(json.dumps(results,indent=2,sort_keys=True))
if __name__=='__main__':
    main()
