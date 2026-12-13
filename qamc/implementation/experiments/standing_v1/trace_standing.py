"""Replay the unmodified general route, without a new writer call or any labels in prompts."""
import argparse
from collections import Counter
from pathlib import Path
import json

from extract_actions import Offline
from sample_run import ev, key, indices
from standing_data import HERE, cohort, blinded, pin


def influence_shape(answer,task,history,lanes):
    if 'influence' not in lanes: return None
    try:
        body=ev.core.parse_object(answer)
        if body.keys()-lanes.keys(): return 'unexpected field'
        if 'influence' not in body: return 'missing field'
        ranks=ev.core.rankings(ev.core.public(task,history),body['influence'])
        return 'complete'
    except (KeyError,TypeError,AttributeError,ValueError) as err:
        if str(err)=='Estimator memory identity':
            ids=[r.get('memory_id') for r in body['influence']['rankings'] if isinstance(r,dict)]
            if sorted(map(str,ids))==sorted('M'+str(i+1) for i in range(len(history))):
                return 'IDs M1 to Mn'
        if str(err) in ('Estimator memory identity','Estimator ranking fields',
                        'Estimator ranking envelope','Expected complete ABC permutation; no default',
                        'Incomplete estimator coverage'): return str(err)
        return 'other parse error'


def one_label_per_source(raw,sources):
    """Exploratory labels. No rank interpolation or re-entry into the controller."""
    ranks=ev.core.parse_object(raw)['influence']['rankings']
    if any(not isinstance(r,dict) or set(r)!={'memory_id','order'} for r in ranks):
        return None
    here=[r['memory_id'] for r in sources]
    labels={r['memory_id']:str(r['order']).strip().upper() for r in ranks}
    if len(here)!=len(ranks) or set(here)!=set(labels) or not set(labels.values())<=set('ABC'):
        return None
    return ''.join(labels[k] for k in here)


def trace(root):
    folder=root/'test'
    api=Offline(folder)
    inputs=[blinded(r) for r in cohort(root,'test')]
    logs=json.loads((folder/'outputs.json').read_bytes())
    observed=[]
    for row,log in zip(inputs,logs,strict=True):
        task,sources=ev.public(row)
        calls=[]; fields=[]
        def request(stage,wire):
            if stage=='Writer':
                if log['action']=='KEEP':
                    payload=json.loads(wire['messages'][1]['content'])
                    assert indices(sources,(payload['history'],payload['uses']))==log['visible']['compiled']
                return dict(answer=None,status='REQUEST_FAILED')
            assert log['stages']['controller-'+str(len(calls))]==key(wire)
            calls.append(stage)
            answer=api.wire(wire)
            if stage=="PacketPreparation": fields.append(answer)
            return dict(answer=answer,status='OK' if answer else 'REQUEST_FAILED')
        record=ev.entry_render.generate(task,sources,request)
        assert calls==['ExtensionRoute','PacketPreparation','ExtensionPlan'][:len(calls)]
        assert len(calls)==len(log['stages'])-2 and log['action']==record['action']
        assert (len(calls)<3)==(log['visible']['compiled']==[])
        shape=influence_shape(fields[0] if fields else None,task,sources,record['lanes'])
        if shape is not None:
            assert (shape=='complete')==(record['lanes']['influence']=='OK')
        labels=one_label_per_source(fields[0],sources) if shape=='Expected complete ABC permutation; no default' else None
        observed.append(dict(stages=calls,lanes=record['lanes'],action=record['action'],ranking=shape,labels=labels))
    return observed


def summarize(rows,traces):
    assert len(rows)==len(traces)==200
    counts=Counter()
    for r,t in zip(rows,traces,strict=True):
        m=r['arms']
        assert r['action']==t['action']
        bucket=len(t['stages'])
        need=set(r['required'])
        selected=set(m['compiled']['visible'])
        assert (bucket in (1,2))==(selected==set())==(m['empty']['request']==m['compiled']['request'])
        counts[bucket,'dialogues']+=1
        counts[bucket,'applicable']+=len(need)
        counts[bucket,'applicable_retained']+=len(need & selected)
        counts[bucket,'dialogues_with_applicable']+=int(bool(need))
        counts[bucket,'invalid_field']+=int(any(status!='OK' for status in t['lanes'].values()))
    return {stage:{k:counts[idx,k] for i,k in counts if i==idx}
            for idx,stage in enumerate(['no field requested','no usable packet','retained'],1)}


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('root',type=Path)
    cli.add_argument('--save',action='store_true')
    args=cli.parse_args()
    if not __debug__: raise SystemExit('Use assertions')
    traces=trace(args.root)
    rows=json.loads((HERE/'actions.json').read_bytes())
    print(json.dumps(summarize(rows,traces)))
    print(Counter(x['ranking'] for x in traces))
    if args.save:
        pin(HERE/'stages.json',[{k:v for k,v in row.items() if k not in ('labels','ranking')} for row in traces])
        pin(HERE/'ranking.json',[x['ranking'] for x in traces])
        pin(HERE/'singles.json',[x['labels'] for x in traces])
