"""Count how many preference errors separate each fully correct answer from its paired alternative."""
from collections import Counter
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / "reports/qamc_contextual_match_v2_20261112"


def read(name):
    return json.loads((BASE / (name + '.json')).read_bytes())


def matched():
    q = read('rpeval_release_five_v1/ANONYMOUS')
    g = read('rpeval_gpt41_five_release_v1/SCORES')
    for key, rows in [('Qwen', q['rows']), ('GPT-4.1', g)]:
        for row in rows:
            if not row['track'].endswith('/multi'):
                continue
            s = row['scores']
            if key == 'Qwen':
                s = dict(zip(q['arms'],s))
            if all(v and v.get("Micro") is not None and v.get("Macro") is not None for v in s.values()):
                yield key, row, s['QAMC'], s['DES2GEN']
    for r in read('rpeval_qwen_release_components_v1/SCORES'):
        if r['track'].endswith('/multi'):
            for name, arm in [('veto','ALLOW_READER_DENIAL'), ('projection','WITHOUT_PROJECTION')]:
                yield name, r, r['scores']['QAMC'], r['scores'][arm]


def extract():
    freq = Counter()
    for name, row, a, b in matched():
        m = row['positions']
        for s in (a,b):
            assert 0 <= s['Micro'] <= m and s['Macro'] == int(s['Micro'] == m)
        flag = a['Macro'] - b['Macro']
        difference = abs(a['Micro']-b['Micro']) if flag else 0
        frequency = (name, row['track'].split('_')[0], flag, difference)
        freq[frequency] += 1
    return [[*k, n] for k,n in sorted(freq.items())]


def counts(data, split=None):
    result = {}
    for key in ('Qwen','GPT-4.1','veto','projection'):
        chosen = [(w, e, n) for s, t, w, e, n in data if s == key and (not split or t == split)]
        num = sum(n for w,e,n in chosen)
        values = [sum(n for w,e,n in chosen if w == side and (e >= 2) == many)
                  for many in (False,True) for side in (1,-1)]
        result[key] = [num,*values,values[0]-values[1]+values[2]-values[3]]
    return result


if __name__ == '__main__':
    path = HERE/'breadth.json'
    if BASE.exists():
        data = extract()
        if path.exists():
            assert data == json.loads(path.read_bytes())
        else:
            path.write_text(json.dumps(data, separators=(',',':'))+'\n', encoding='utf8')
    else:
        data = json.loads(path.read_bytes())
    for split in ('explicit','implicit',None):
        print(split, counts(data,split))
