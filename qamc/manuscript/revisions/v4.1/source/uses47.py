"""Exact matches along two input changes, using only anonymous counts.
Each row gives slot count, whether Compiled and Records use the same writer
request, change from Prior Drive to Records and the Qwen and GLM results.
Each grader has Compiled, Prior Drive, Records in that order. Each outcome
is [number of correct slots, exact hit]. Null marks an invalid grade.
"""
from collections import Counter
from pathlib import Path
import json


def report(tape):
    summary = {}
    for j, judge in enumerate(('Qwen','GLM')):
        rows = [g[j] for _, _, _, g in tape if g[j][2] is not None]
        deltas = []
        for first, second in ((1,2),(2,0)):
            delta = Counter(row[second][1]-row[first][1] for row in rows)
            deltas.append([delta[1], delta[0], delta[-1]])
        summary[judge] = {
            'n': len(rows),
            'whole_P_R_C': [sum(row[a][1] for row in rows) for a in (1,2,0)],
            'step_wins_ties_losses': deltas,
        }
        for category in sorted(set(row[2] for row in tape)):
            sample = [g[j] for _, _, k, g in tape if k == category and g[j][2] is not None]
            summary[judge][category] = [len(sample)] + [sum(row[a][1] for row in sample) for a in (1,2,0)]
    return summary


def verify():
    rows = json.loads(Path(__file__).with_suffix(".json").read_bytes())
    assert len(rows) == 47 and sum(v[0] for v in rows) == 283
    assert sum(v[1] for v in rows)==26
    for n, same, category, votes in rows:
        assert len(votes)==2
        for v in votes:
            assert len(v)==3 and v[0] and v[1]
            assert all(m is None or (0<=m[0]<=n and m[1]==int(m[0]==n)) for m in v)
            if same:
                assert v[0]==v[2]
            if category=='same':
                assert v[1]==v[2]
    assert sum(v[3][1][1][1] for v in rows)==41
    s=report(rows)
    assert s['Qwen']['n']==47 and s['GLM']['n']==46
    assert s['Qwen']['whole_P_R_C']==[34,27,27] and s['GLM']['whole_P_R_C']==[40,30,29]
    assert s['Qwen']['step_wins_ties_losses']==[[0,40,7],[0,47,0]]
    assert s['GLM']['step_wins_ties_losses']==[[0,36,10],[0,45,1]]
    return s


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
