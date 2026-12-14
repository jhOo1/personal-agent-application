"""Complete only the four missing counterfactual inputs in the price comparison."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'price_switch_v1'))
import exposure as e
from run_grid import ev, tie, single_owner, MeasuredClient
from grid import digest

TARGETS=[('tied',[18,19],0),('tied',[24,25],0),('tied',[28,29],0),('unique',[27],1)]


def args(wire):
    cleaned={k:v for k,v in wire.items() if k not in ('stream','stream_options')}
    return dict(cleaned,model=ev.WRITER)


def missing(root):
    check=e.check()
    for price,source,builder,cache in (('tied',e.TIED,e.grid.verify,'qamc-tied-grid'),
                                       ('unique',e.UNIQUE,e.unique_minimum,'price_switch_v1')):
        old=root/cache
        assert (old/'calls').is_dir()
        api=ev.Transport(old,True)
        layout=builder()
        rows=json.loads(source.read_bytes())['rows']
        plans={}
        matched={}
        for i, (((task,src),gold),row) in enumerate(zip(layout,rows,strict=True)):
            public=dict(question=task['query'],history=[x['text'] for x in src])
            assert ev.public(public)==(task,src)
            plan=ev.task_plan(public,api)
            assert (digest(plan) if plan else None)==row['plan']
            plans[i]=plan
            for a in e.PURE:
                arm=row['arms'][a]
                if arm['request'] is None:
                    continue
                shown=[v for v in src if v['memory_id'] in arm['visible']]
                wire=ev.controlled(task,plan,(shown,{}))
                k=digest(args(wire))
                assert k==arm['request']
                raw=api.wire(wire)
                assert (digest(raw) if raw else None)==arm['answer']
                assert tie.choose(raw)==arm['choice']
                assert matched.setdefault(k,arm['choice'])==arm['choice']
        for gap in check['missing_'+price]:
            mode,={m for i,m in gap}
            wires=[]
            for i,_ in gap:
                ((task,src),gold)=layout[i]
                wanted=['required','secondary'][:mode+1]
                shown=[v for v,role in zip(src,gold['roles'],strict=True) if role in wanted]
                assert len(shown)==mode+1
                wires.append(ev.controlled(task,plans[i],(shown,{})))
            wire=wires[0]
            assert all(w==wire for w in wires) and wire['temperature']==0
            k=digest(args(wire))
            assert k not in matched
            present=(api.root/(digest([args(wire),0])+'.json')).exists()
            yield dict(price=price,rows=[i for i,m in gap],mode=mode,request=k,
                       cached=present),wire,api if present else None


def run(root, register=False, live=False, check=False):
    assert ev.WRITER=='qwen3.8-flash-next' and not root.is_relative_to(HERE.parents[3])
    slots=list(missing(root))
    assert [(d['price'],d['rows'],d['mode']) for d,w,c in slots]==TARGETS
    assert len(set(d['request'] for d,w,c in slots))==len(slots)
    manifest=HERE/'inputs.json'
    items=[d for d,w,c in slots]
    if register:
        with manifest.open('x',encoding='utf8',newline='\n') as f:
            f.write(json.dumps(items,indent=1)+'\n')
    assert items==json.loads(manifest.read_bytes())
    print('Cases',sum(len(x['rows']) for x in items),'distinct',len(slots),'cached',sum(x['cached'] for x in items))
    if check or register:
        return
    folder=root/'price_coverage_v1'
    if live:
        n=root/'standing_v1'
        b=root/'benchpres-full-qwen'
        assert (b/'PAUSE').read_text('utf-8-sig').startswith('standing_v1 ')
        assert json.loads((b/'receipts/status.json').read_bytes())['state']=='paused'
        assert (n/'test/outputs.json').exists() and time.time()-(n/'test/timings.jsonl').stat().st_mtime>=65
        assert not (n/'PAUSE').exists()
        folder.mkdir(exist_ok=True)
    else:
        assert (folder/'calls').is_dir()
    with single_owner(folder):
        api=ev.Transport(folder, True)
        if live:
            api.client=MeasuredClient(folder)
            assert len(api.client.request_counts) in (3, 4)
            assert api.client.load_stage('fixed-price',4)==4
        def one(slot):
            data,wire,cached=slot
            answer=(cached or api).wire(wire)
            return dict(price=data['price'],rows=data['rows'],mode=data['mode'],
                        choice=tie.choose(answer),request=data['request'])
        with ThreadPoolExecutor(max_workers=4) as pool:
            values=list(pool.map(one,slots))
        out=folder/'extra.json'
        if live:
            ev.save(out,values)
        assert json.loads(out.read_bytes())==values
        print('Parsed',sum(d['choice'] is not None for d in values))


if __name__=='__main__':
    from argparse import ArgumentParser
    p=ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    mode=p.add_mutually_exclusive_group()
    for key in ('live','register','check'):
        mode.add_argument('--'+key,action='store_true')
    a=p.parse_args()
    if not __debug__:
        raise RuntimeError('Use assertions')
    run(a.root.resolve(),a.register,a.live,a.check)
