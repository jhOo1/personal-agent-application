"""Hold each Drive history fixed and swap its request with a request from another topic."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

from evaluate import build, HERE, public, entry_render, Transport, PROMPTS, core, save

PAIRS = ((58,65), (147,62), (49,35), (144,196), (115,8),
         (99,148), (97,12), (166,164), (151,171), (181,69))


class WriterReached(Exception):
    pass


def until_writer(row, api):
    task, src = public(row)
    target = 'M'+str(row['position'])
    stages = []
    prior_wire = core.text_request(PROMPTS['IPE'],core.public(task,src).payload())

    def ask(stage, wire):
        stages.append(stage)
        if stage == 'Writer':
            system, user = wire['messages']
            if system['content'] == 'You are a helpful assistant':
                # Special native writers render a literal list of source texts, or [].
                text = src[row['position']]['text']
                visible = text in user['content'] or json.dumps(text)[1:-1] in user['content']
            else:
                packet = json.loads(user['content'])
                assert packet['task']==task
                visible = target in [s['memory_id'] for s in packet['history']]
            raise WriterReached(visible)
        answer = api.wire(wire)
        return dict(status='OK' if answer else 'REQUEST_FAILED', answer=answer)

    visible = None
    try:
        entry_render.generate(task, src, ask)
    except WriterReached as e:
        visible = e.args[0]
    # Diagnostic prior evaluated in isolation, even for a bypassed request.
    try:
        reply = core.parse_object(api.wire(prior_wire))
        role = core.rankings(core.public(task,src),reply)[target][0]
        assert role in 'ABC'
    except (TypeError,ValueError,AttributeError,KeyError):
        role=None
    return dict(visible=visible, role=role, first=stages[0], stages=stages)


def swap(archive,directory,phase):
    data,meta=build(archive)
    assert meta==json.loads((HERE/'manifest.json').read_bytes())
    selected={r['id']:r for r in data if r['tag']=='C'}
    other={i:j for a,b in PAIRS for i,j in ((a,b),(b,a))}
    assert len(other)==20 and set(selected)==set(other) and all(i!=j for i,j in other.items())
    assert all(len(r['history'][r['position']]) < len(selected[r['id']]['history'][r['position']])
               for r in data if r['tag']=='A')
    if phase=='check':
        print(len(selected),'fixed histories in',len(PAIRS),'pairs')
        return
    api=Transport(directory,phase=='verify')
    previous={r['id']:r for r in json.loads((directory/'full.json').read_bytes()) if r['role']=='C'}

    def compare(i):
        r=selected[i]
        original=until_writer(r,api)
        arm=previous[i]['arms']['compiled']
        assert original['visible']==(f"M{r['position']}" in arm['visible'])
        new=dict(r,question=selected[other[i]]['question'])
        assert new['question']!=r['question'] and new['history']==r['history']
        switch=until_writer(new,api)
        return dict(id=i, paired=other[i], original=original, swapped=switch)

    with ThreadPoolExecutor(max_workers=10) as pool:
        rows=list(pool.map(compare,selected))
    save(directory/'query_swap.json',rows)
    print('visibility',Counter((r['original']['visible'],r['swapped']['visible']) for r in rows))
    print('prior',Counter((r['original']['role'],r['swapped']['role']) for r in rows))
    print('first call',Counter((r['original']['first'],r['swapped']['first']) for r in rows))


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('archive',type=Path)
    p.add_argument('directory',type=Path)
    p.add_argument('phase',choices=('check','run','verify'))
    swap(**vars(p.parse_args()))
