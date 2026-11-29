"""Verify the deployable source-only policy against both archives before scoring."""
from collections import Counter
from pathlib import Path
import json
from policy import visible_history

HERE = Path(__file__).resolve().parent
RUN = HERE.parents[2] / 'runs' / HERE.parent.name


def main():
    older = json.loads((RUN/'persist_exposure_fr3_v1/RESULTS.json').read_bytes())['rows']
    newer = json.loads((HERE.parent/'persist_breadth_live_competition_v1/RESULTS.json').read_bytes())['rows']
    first = {(r['uid'],r['draw']):r['shown'] for r in newer if r['arm']=='SELECTED'}
    counts = Counter()
    for row in older:
        n=first[row['uid'],row['repeat']]
        m=(row['exposure'] or {}).get('count')
        # Disjoint placeholders ensure that item overlap cannot influence the gate.
        p=None if n is None else list(range(n))
        c=None if m is None else list(range(-1,-1-m,-1))
        calls=[]
        def external():
            calls.append(1)
            return ['external']
        a,b=visible_history(p,c),visible_history(p,c,external)
        if n is None:
            assert a is None and b is None and not calls
        elif m is not None and (m==0) != (n==0):
            assert a==[] and b==['external'] and len(calls)==1
            counts['external_invocations']+=1
            counts['api_changes']+=n>0
        else:
            assert a==p and b==p and not calls
        counts['windows']+=1
    assert counts == {'windows':111,'external_invocations':14,'api_changes':7}
    assert visible_history(['B','A'], ['C']) == ['B','A']
    assert visible_history([], None) == []
    assert visible_history(None, []) is None
    print(dict(counts))


if __name__=='__main__':
    main()
