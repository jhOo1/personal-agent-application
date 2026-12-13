"""Recheck the staging counts and descriptive, post hoc role analysis offline."""
from collections import Counter
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent


def read(stem):
    return json.loads((HERE/(stem+'.json')).read_bytes())


def diagnose():
    records=read('actions')
    counts=Counter()
    for r,trace,failure,labels in zip(records,read('stages'),read('ranking'),read('singles'),strict=True):
        a=r['arms']
        field=trace['lanes'].get('influence')
        assert (field is None)==(failure is None)
        assert (field=='OK')==(failure=='complete')
        assert r['action']==trace['action']
        target=set(r['required'])
        seen=set(a['compiled']['visible'])
        assert (not seen)==(trace['action']=='EMPTY_NATIVE')
        retained=len(seen & target)
        stage=len(trace['stages'])
        counts['n']+=1
        counts['asked']+=int(bool(field))
        counts['full_rank']+=int(field=='OK')
        counts['empty']+=int(not seen)
        counts['empty_needed']+=int(bool(target) and not seen)
        counts['needed']+=len(target)
        counts['kept']+=retained
        counts[f'stage_{stage}_loss']+=len(target)-retained
        if labels is None: continue
        assert field=='INVALID_GENERALIST_CONTRACT'
        assert len(labels)==r['n'] and set(labels)<=set('ABC')
        counts['singleton_profiles']+=1
        counts['singleton_needed']+=len(target)
        counts['singleton_visible']+=retained
        counts['singleton_spurious']+=len(seen-target)
        for j,letter in enumerate(labels):
            counts[('applicable_' if j in target else 'other_')+letter]+=1
    assert counts['n']==200
    return dict(counts)


if __name__=='__main__':
    print(diagnose())
