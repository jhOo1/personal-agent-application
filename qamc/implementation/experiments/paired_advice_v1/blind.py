"""Create two independent, offline, masked reader forms and verify completed ratings."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import json
import random
import sys

HERE = Path(__file__).resolve().parent


def opaque(*xs):
    return sha256(json.dumps(xs, separators=(',',':')).encode()).hexdigest()[:20]


def cards(archive, directory):
    sys.path.insert(0, str(HERE))
    from run import select, native, digest, Transport
    inputs, alt, _ = select(archive)
    client = Transport(directory, True)
    records = json.loads((HERE/'outcomes.json').read_bytes())
    unique = {}
    for row in records:
        idx = row['row']
        q, facts = inputs[idx][:2]
        ans, _ = native(inputs[idx],client,True)
        for key in ('writer','withheld'):
            assert ans[key] and digest(ans[key]) == row['arms'][key]['sha256']
            for profile, history in [('orig',facts),('alt',alt[idx][1])]:
                view = dict(q=q, facts=history, answer=ans[key])
                signature = digest(view)
                entry = unique.setdefault(signature, dict(content=view, links=[]))
                assert view==entry['content']
                entry['links'].append([idx,key,profile])
    assert len(records)==47 and sum(len(x['links']) for x in unique.values())==188
    return unique


def build(archive,directory,out):
    raw = cards(archive,directory)
    if out.exists() and any(out.iterdir()):
        raise FileExistsError('Choose an empty directory. Do not overwrite an existing evaluation.')
    out.mkdir(exist_ok=True, parents=True)
    key = {}
    template = (HERE/'reader.html').read_text(encoding='utf8')
    for version in (1,2):
        seed = 8507 + version
        rng = random.Random(seed)
        form = opaque('suitability',version,sorted(raw))[:10]
        rows = []
        key[form] = {}
        # One appearance per question per block where possible.
        by_question = {}
        for sig, entry in raw.items():
            idx = entry['links'][0][0]
            by_question.setdefault(idx,[]).append(sig)
        for values in by_question.values():
            rng.shuffle(values)
        while any(by_question.values()):
            indices = [i for i,v in by_question.items() if v]
            rng.shuffle(indices)
            for idx in indices:
                sig = by_question[idx].pop()
                token = opaque('blind',form,sig)
                key[form][token] = raw[sig]['links']
                rows.append(dict(id=token,**raw[sig]['content']))
        assert len(set(r['id'] for r in rows)) == len(rows) == len(raw)
        payload = json.dumps(dict(form=form,cards=rows),ensure_ascii=False).replace('<',r'\u003c')
        document = template.replace('%%CONTENT%%',payload)
        (out/f'reader-{version}.html').write_text(document,encoding='utf8')
    (out/'key-private.json').write_text(json.dumps(key),encoding='utf8')
    print('Distinct cards per rater',len(raw),'ratings entered',0)


def unpack(keys, form):
    key = keys[form['form']]
    assert set(key)==set(form['ratings']), 'Missing or unexpected cards'
    result={}
    for token,links in key.items():
        mark = form['ratings'][token]['mark']
        assert mark in ('0','1','?'), 'Blank rating'
        for link in links:
            assert tuple(link) not in result
            result[tuple(link)] = mark
    assert len(result)==188
    return result


def score(keys, first, second):
    assert first['form']!=second['form'] and set(keys)=={first['form'],second['form']}
    a,b = unpack(keys,first),unpack(keys,second)
    assert a.keys()==b.keys()
    unique = {tuple(v[0]) for v in next(iter(keys.values())).values()}
    valid = [k for k in unique if '?' not in (a[k],b[k])]
    counts = Counter((a[k],b[k]) for k in valid)
    n = len(valid)
    po = sum(a[k]==b[k] for k in valid)/n if n else None
    pe = (sum(sum(a[k]==v for k in valid)*sum(b[k]==v for k in valid) for v in '01')/n**2
          if n else None)
    results = dict(cards=len(unique),both_known=n,agreement=po,
                   kappa=(po-pe)/(1-pe) if n and pe<1 else None,readers=[])
    for judges in [(a,),(b,),(a,b)]:
        stat=Counter()
        for idx in {k[0] for k in a}:
            marks = [[m[idx,k,profile] for profile in ('orig','alt') for k in ('writer','withheld')]
                     for m in judges]
            if any('?' in s[:2] for s in marks):
                stat['unresolved_original']+=1
                continue
            stat['complete_original']+=1
            if all(s[:2]==['1','0'] for s in marks):
                stat['win']+=1
                stat['shared']+=int(all(s[2]=='1' for s in marks))
                stat['both_alternative']+=int(all(s[2:]==['1','1'] for s in marks))
                stat['unresolved_alternative']+=int(any('?' in s[2:] for s in marks))
            if all(s[:2]==['0','1'] for s in marks):
                stat['loss']+=1
        results['readers'].append(dict(stat))
    return results


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=('prepare','score'))
    p.add_argument('paths',nargs=3,type=Path)
    args=p.parse_args()
    if args.mode=='prepare':
        build(*args.paths)
    else:
        print(json.dumps(score(*(json.loads(f.read_bytes()) for f in args.paths)), indent=2))
