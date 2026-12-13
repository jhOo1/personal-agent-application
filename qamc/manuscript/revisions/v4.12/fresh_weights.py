"""Question-weighted system comparison with the two repeated Des2Gen splits.

Only the implicit multiple split changes in this 300-profile comparison.
Inputs for the new split are keyed by release index. The released original
scores remain partially anonymous. No matching on outcome similarity.
"""
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
from zipfile import ZipFile
import json
import sys

from bounds import bounds

HERE = Path(__file__).resolve().parent


def frequencies(archive, revision):
    with ZipFile(archive) as z:
        exp, imp = [json.loads(z.read(f'RPEval-{revision}/benchmark_dataset/{kind}_preference/multi_testset.json'))
                    for kind in ('explicit','implicit')]
    counts = Counter(r['question'] for r in exp+imp)
    assert len(counts)==50 and len(exp)==len(imp)==150
    return [[len(r['intent_type']), counts[r['question']]] for r in imp]


def evaluate(folder, archive=None):
    strata = json.loads((folder/'strata.json').read_bytes())
    split = json.loads((folder/'des2gen_split.json').read_bytes())
    fresh = split['rerun']['implicit_preference/multi']
    vector = json.loads((folder/'weights150.json').read_bytes())
    if archive:
        assert vector == frequencies(archive, split['revision'])
    assert len(fresh)==len(vector)==150
    observed = Counter((b['m'],v[2]) for b in strata if b['t']=='imp' for v in b['obs'])
    assert Counter(map(tuple,vector))==observed
    credit = F(0)
    for j,((i,n,h,y),(size,freq)) in enumerate(zip(fresh,vector)):
        assert j == i and n == size and y == int(h == n)
        credit += y*F(2,freq)
    seen = [0,0]
    for b in strata:
        cells = [x[3] for x in b['obs'] if x[3] is not None] + b['left']
        for a,d in cells:
            seen[0] += a
            if b['t']=='exp':
                assert d in (0,1)
                seen[1] += d
        # Subtract all new implicit Des2Gen credits separately by actual frequency.
        if b['t']=='imp':
            for cell in cells:
                cell[1] = 0
    seen[1] += sum(v[3] for v in fresh)
    assert seen==[185,109]
    raw = bounds(strata,lambda m,r,n:F(2,n),'systems')
    return [round(v-float(credit),8) for v in raw]


if __name__=='__main__':
    folder = HERE if (HERE/'des2gen_split.json').is_file() else HERE.parents[2]/'manuscript/revisions/v4.12'
    print(evaluate(folder, sys.argv[1] if len(sys.argv)>1 else None))
