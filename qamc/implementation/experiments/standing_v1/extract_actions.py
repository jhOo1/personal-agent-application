"""Offline replay, scoring and ledger export for the registered experiment."""
from collections import Counter
from pathlib import Path
from argparse import ArgumentParser
import json
import sys

import sample_run as s
from standing_data import HERE, ARMS, verified, PROMPT, pin, cohort, blinded, reference, manifest
from native import native_rows, normalized_calls, canonical_calls
from estimate import estimate


def triples(calls):
    out = Counter()
    for (fn,fields),mult in calls.items():
        for key,value in fields:
            out[fn,key,value] += mult
    return out


def parsed(lines,parser=normalized_calls):
    if not lines:
        return None
    try:
        return parser(lines)
    except (ValueError,SyntaxError,TypeError):
        return None


def item(row, cached):
    gold = parsed(row['api_calls'])
    goldset = reference(row)
    requests = sorted(set(cached['writers'].values()))
    result = dict(id=row['example_id'],n=len(row['all_standing_instructions']),
                  required=goldset, gold_ok=gold is not None,
                  gold_strict=bool(parsed(row['api_calls'], canonical_calls)),
                  plan=cached['plan'],action=cached['action'],
                  specialist=cached['specialist'],arms={})
    for a in ARMS:
        lines = cached['drafts'].get(a)
        pred = parsed(lines)
        k = cached['writers'].get(a)
        available = gold is not None and pred is not None
        result['arms'][a] = dict(
            visible=cached['visible'][a], request=None if k is None else requests.index(k),
            parsed=pred is not None, strict=bool(parsed(lines,canonical_calls)),
            hit=int(available and gold==pred),
            omitted=(triples(gold)-triples(pred)).total() if available else None,
            added=(triples(pred)-triples(gold)).total() if available else None)
    return result


def export(root, rows, logs):
    public = [item(row,log) for row,log in zip(rows,logs,strict=True)]
    gold = [row['api_calls'] for row in rows]
    for a in ARMS:
        preds = [log['drafts'][a] if current['arms'][a]['parsed'] else []
                 for current,log in zip(public,logs,strict=True)]
        scores = native_rows(root,gold,preds)
        for example,score in zip(public,scores,strict=True):
            example['arms'][a].update(score)
    return public


class Offline:
    client=None

    def __init__(self, folder):
        self.api=s.ev.Transport(folder,True)
        self.files={}
        self.costs={}

    def wire(self, payload):
        out = self.api.wire(payload)
        args = {k:v for k,v in payload.items() if k not in ('stream','stream_options')}
        args['model'] = s.MODEL
        k=s.key(payload)
        stat = Counter(unique=1)
        found=[]
        for i in range(2):
            f = self.api.root / (s.ev.digest([args,i])+'.json')
            if found and found[-1].get('answer'):
                assert not f.exists()
                break
            assert f.is_file()
            info=json.loads(f.read_bytes())
            found.append(info)
            stat['attempts']+=1
            if info.get('answer'):
                assert out==info['answer']
                u=info.get('usage') or {}
                if u:
                    assert u['prompt_tokens']+u['completion_tokens']==u['total_tokens']
                stat.update(valid=1,tokens=u.get('total_tokens',0),usage_missing=int(not u))
            else:
                stat['no_text']+=1
        assert self.costs.setdefault(k,stat)==stat
        assert self.files.setdefault(k,len(found))==len(found)
        return out


def keys(logs,a):
    used=set()
    for r in logs:
        if a in r['writers']:
            used.add(r['writers'][a])
        used.add(r['stages']['plan'])
        if a in ('prior','broad'):
            used.add(r['stages']['prior'])
        if a in ('compiled','records'):
            used.update(v for k,v in r['stages'].items() if k.startswith('controller-'))
    return used


def replay(root,phase):
    directory=root/phase
    assert (directory/'outputs.json').is_file()
    saved=json.loads((directory/'outputs.json').read_bytes())
    rows=cohort(root,phase)
    system=verified(root,PROMPT).decode('utf8').strip()+'\n'+s.SUFFIX
    reader=Offline(directory)
    logs=s.collect(list(map(blinded,rows)),reader,system)
    assert logs==saved
    allocations = {k:keys(logs,k) for k in ARMS}
    allocations['union']=set().union(*allocations.values())
    assert allocations['union']==set(reader.costs)
    counts={}
    for a,ids in allocations.items():
        c=Counter()
        for k in ids:
            c.update(reader.costs[k])
        counts[a]=dict(sorted(c.items()))
    assert counts['union']['attempts']==sum(reader.files.values())==len(list((directory/'calls').glob('*.json')))
    return rows,logs,counts


def extract(root,write=False):
    assert manifest(root)==json.loads((HERE/'cohort.json').read_bytes())
    _,pilot,p_cost=replay(root,'pilot')
    assert s.pilot_ok(pilot)
    rows,logs,costs=replay(root,'test')
    assert len(rows)==200 and len(logs)==200
    public=export(root,rows,logs)
    out=estimate(public)
    for filename,value in (
        ('actions.json',public),('costs.json',dict(pilot=p_cost,test=costs)),('results.json',out)):
        if write:
            pin(HERE/filename,value)
        else:
            assert value==json.loads((HERE/filename).read_bytes())
    print(json.dumps({'contrasts':out['contrasts'],'requests':costs['union']}))


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('--publish-ledger',action='store_true',help='Write aggregate and anonymous files locally.')
    args=parser.parse_args()
    if not __debug__:
        raise RuntimeError('Use assertions')
    extract(args.root.resolve(),args.publish_ledger)
