"""Trace specific three-level ties through counterbalanced, blinded comparisons."""
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
ITEMS = ('own', 'other', 'tie', 'order', 'unknown')
QUESTIONS = ('own_both', 'any_other', 'includes_tie', 'uncertain', 'identical', 'missing')


def read(p):
    return json.loads(p.read_bytes())


def original(root=HERE):
    if (root/'paired_advice').is_dir():
        first, second = root/'paired_advice', root/'paired_confirm'
    else:
        first, second = root.parent/'paired_switch_v1', root.parent/'paired_confirm_v1'
    rows = read(first/'ratings.json')
    for q,t,j,s,v in read(first/'first_lines.json'):
        assert rows[q]['scores'][t][j][s] is None and v in (0,1,2)
        rows[q]['scores'][t][j][s] = v
    first_block = []
    for r in rows:
        a, b = [p['delivery'] for p in r['profiles']]
        assert a['empty'] == b['empty']
        first_block.append(dict(slots=dict(empty=[a['empty']], compiled=[a['compiled'], b['compiled']]),
                                scores=r['scores']))
    second_block = read(second/'grades.json')
    assert len(second_block) == len(first_block) == 24
    return first_block, second_block


def initial(r):
    """Keep cells indexed by recipient then grader. A win requires both graders."""
    l, h = r['slots']['compiled']
    e, = r['slots']['empty']
    scores = r['scores']
    if any(t is None or any(None in p for p in scores[t]) for t in (l,h,e)):
        return 'unrated', []
    margins = []
    ties = []
    for j in (0,1):
        lo, hi = scores[l][j], scores[h][j]
        a, b = lo[0]-hi[0], hi[1]-lo[1]
        g = lo[0]+hi[1]-sum(scores[e][j])
        margins.append((a,b,g))
        ties.extend((s,j) for s,d in enumerate((a,b)) if d==0)
    if min(a+b for a,b,g in margins) <= 0:
        return 'no_swap_win', []
    if all(min(m)>0 for m in margins):
        return 'beats_shared', []
    if ties and all(min(a,b)>=0 for a,b,g in margins):
        return 'tie_gap', ties
    return 'other_gap', []


def stable(votes, recipient):
    """Order 0 places draft 0 first. Order 1 places draft 1 first."""
    assert len(votes)==2 and recipient in (0,1)
    assert all(x in ('A','B','T','U',None) for x in votes)
    if any(x in (None,'U') for x in votes):
        return 'unknown'
    normalized = ['tie' if x=='T' else ('own' if (order ^ int(x=='B'))==recipient else 'other')
                  for order,x in enumerate(votes)]
    return normalized[0] if normalized[0]==normalized[1] else 'order'


def person(cells):
    assert len(cells)==2
    if 'unknown' in cells:
        return 'unknown'
    if 'order' in cells:
        return 'order'
    return cells[0] if cells[0]==cells[1] else 'disagree'


def question(verdicts):
    if 'other' in verdicts:
        return 'any_other'
    if verdicts==['own','own']:
        return 'own_both'
    if all(v in ('own','tie') for v in verdicts):
        return 'includes_tie'
    return 'uncertain'


def count(data, labels):
    assert set(data).issubset(labels)
    return {k: data.count(k) for k in labels}


def possible_own(matrix):
    """An own win needs a unique label in every position. A known mismatch rules it out."""
    return all(x is None or x == ('A' if s==o else 'B')
               for s,side in enumerate(matrix) for judge in side for o,x in enumerate(judge))


def compute(panel, rows):
    assert len(rows)==24 and len(panel)==24
    groups, ties, all_cells, all_people, observed, potential = [], [], [], [], [], []
    for i,(r,x) in enumerate(zip(panel,rows,strict=True)):
        assert x['q']==i
        a, b = r['slots']['compiled']
        expected = 'missing' if None in (a,b) else ('identical' if a==b else 'compare')
        assert x['status']==expected
        old, tied = initial(r)
        groups.append(old)
        if expected!='compare':
            assert x['votes'] is None and not tied
            observed.append(expected)
            potential.append(False)
            continue
        assert len(x['votes'])==2 and all(len(c)==2 for c in x['votes'])
        matrix = [[stable(pair, s) for pair in col] for s,col in enumerate(x['votes'])]
        all_cells.extend(v for cells in matrix for v in cells)
        outcomes = [person(cells) for cells in matrix]
        all_people.extend(outcomes)
        ties.extend(matrix[s][j] for s,j in tied)
        observed.append(question(outcomes))
        potential.append(possible_own(x['votes']))
        assert observed[-1]!='own_both' or potential[-1]
    assert len(observed)==24 and groups.count('tie_gap')==10
    def bygroup(k):
        return count([v for old,v in zip(groups,observed,strict=True) if old==k],QUESTIONS)
    limits = {k:sum(v for old,v in zip(groups,potential,strict=True) if k=='all' or old==k)
              for k in ('all','tie_gap','beats_shared')}
    return dict(all=count(observed,QUESTIONS), tie_gap=bygroup('tie_gap'), own_upper=limits,
                beats_shared=bygroup('beats_shared'), old_tied_cells=count(ties,ITEMS),
                all_cells=count(all_cells,ITEMS), recipients=count(all_people,ITEMS+('disagree',)))


def verify(path=None, root=HERE):
    data = read(path or root/'duels.json')
    assert len(data)==48 and [x['block'] for x in data]==[0]*24+[1]*24
    results = [compute(panel, data[b*24:(b+1)*24]) for b,panel in enumerate(original(root))]
    for r,n,m in zip(results,(5,3),(22,23),strict=True):
        assert sum(r['beats_shared'].values())==n and sum(r['all_cells'].values())==m*4
    return results


if __name__ == '__main__':
    import sys
    print(json.dumps(verify(Path(sys.argv[1]) if len(sys.argv)>1 else None), indent=2))
