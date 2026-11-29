"""Count directly observable performance opportunities on the other eleven DEV roots."""
from collections import Counter, defaultdict
from itertools import product
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
RUN=HERE.parents[2]/'runs'/HERE.parent.name
BU='beneficial_memory_usage'


def outcome(track,scores):
    if track==BU:
        return None if scores[0] is None else int(scores[0]==3)
    if any(x is not None and x>=3 for x in scores):
        return 0
    return None if None in scores else 1


def main():
    old=json.loads((RUN/'persist_exposure_fr3_v1/RESULTS.json').read_bytes())
    original={r['uid'] for r in old['rows']}
    archive=json.loads((RUN/'persist_external_remaining_sources_v1/private/SETTLED.json').read_bytes())
    panel=defaultdict(dict)
    for row in archive['rows']:
        if row['arm'] in ('SELECTED','MEMGATE'):
            k=row['draw'],row['arm']
            cells=panel[row['uid'],row['track']]
            if k in cells:
                raise ValueError('Duplicate endpoint')
            cells[k]=row
    ids={uid for uid,_ in panel}
    assert len(ids)==len(panel)==11 and len(original)==49 and not ids & original
    result=defaultdict(Counter)
    for (_,track),cells in panel.items():
        n=1 if track==BU else 3
        assert len(cells)==2*n
        for j in ('GPT','Qwen'):
            c=result[f'{track}/{j}']
            primary=outcome(track,[cells[i,'SELECTED'][j] for i in range(1,n+1)])
            possible={outcome(track,[cells[i,arm][j] for i,arm in enumerate(arms,1)])
                      for arms in product(('SELECTED','MEMGATE'),repeat=n)}
            c['roots']+=1
            c['primary_'+{0:'fail',1:'pass',None:'unknown'}[primary]]+=1
            c['known_primary_fail_and_observed_possible_pass']+=primary==0 and 1 in possible
            c['unknown_primary_and_observed_possible_pass']+=primary is None and 1 in possible
            c['known_primary_pass_and_observed_possible_fail']+=primary==1 and 0 in possible
    return result


if __name__=='__main__':
    print(json.dumps(main(),indent=2,sort_keys=True))
