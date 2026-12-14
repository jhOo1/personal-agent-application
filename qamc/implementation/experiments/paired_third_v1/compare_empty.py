"""Verify the stored answers before requesting comparisons and replay every vote."""
import argparse
from pathlib import Path
import json
import sys
import time

from third import HERE, duels, schedule, report
import prefer as p

ev,saved=p.ev,p.saved


def empty_texts(archive,private):
    cards,_,groups=p.blind24.restore(archive,private/'paired_switch_v1')
    for q,both in enumerate(groups):
        assert both[0]['empty']==both[1]['empty']
        card=cards[q,both[0]['empty'],0]
        yield card['answer']
    directory=private/'paired_confirm_v1'
    rows=saved.checked(archive)
    cache=p.Cache(directory)
    plans={q:ev.task_plan(rows[2*q],cache) for q in range(24)}
    supplies={i:saved.packets(r,cache) for i,r in enumerate(rows)}
    wires,aliases=saved.writer_inputs(rows,plans,supplies)
    for q in range(24):
        k=aliases[q,'empty',0]
        assert k[:2]==(q,'base')
        yield p.Cache(directory/('draw-'+ev.digest(k))).wire(wires[k])


def enroll(archive,private):
    old,manifest=p.enroll(archive,private)
    assert manifest==p.read(p.HERE/'schedule.json')
    assert p.read(private/'paired_preference_v1'/'scores.json')==p.read(p.HERE/'duels.json')
    previous={ev.digest(wire) for wire in old.values()}
    schedule_rows=schedule()
    empty=list(empty_texts(archive,private))
    assert len(empty)==48 and all(empty)
    jobs={}
    for b,extract in enumerate((p.earlier,p.later)):
        for q,cards in enumerate(extract(archive,private)):
            i=24*b+q
            ref=empty[i]
            status=schedule_rows[i]['status']
            texts=[c['answer'] for c in cards]
            if status=='reuse':
                assert ref in texts and texts[0]!=texts[1]
            if status!='compare':
                continue
            assert len(set(texts+[ref]))==3 and all(texts)
            for s,c in enumerate(cards):
                choices=(c['answer'],ref)
                for j,model in enumerate(p.JUDGES):
                    for order in (0,1):
                        payload={'问题':c['question'],'历史':c['history'],
                                 '回答 A':choices[order],'回答 B':choices[1-order]}
                        jobs[b,q,s,j,order]=ev.args_for(model,p.SYSTEM,payload)
    ids={ev.digest(wire) for wire in jobs.values()}
    assert len(ids)==len(jobs)==192 and not ids.intersection(previous)
    return jobs,dict(rows=schedule_rows,judges=p.JUDGES,count=len(jobs),
                     digest=ev.digest([ev.digest([k,v]) for k,v in sorted(jobs.items())]))


def run(archive,private,freeze=False,live=False,replay=False):
    assert not private.resolve().is_relative_to(HERE.parents[3])
    jobs,manifest=enroll(archive,private)
    plan=HERE/'schedule.json'
    if freeze:
        with plan.open('x',encoding='utf8',newline='\n') as f:
            json.dump(manifest,f,ensure_ascii=False,indent=1)
            f.write('\n')
    assert p.read(plan)==manifest
    print(manifest['count'],manifest['digest'],flush=True)
    if not (live or replay):
        return
    folder=private/HERE.name
    if live:
        b=private/'benchpres-full-qwen'
        assert (b/'PAUSE').read_text('utf-8-sig').startswith('standing_v1 f5742cb6')
        assert p.read(b/'receipts/status.json')['state']=='paused'
        assert (private/'price_coverage_v1/extra.json').is_file()
        assert (private/'standing_v1/test/outputs.json').is_file()
        assert not (folder/'scores.json').exists()
        for base in [b/'receipts',private/'standing_v1/test',private/'price_coverage_v1',folder]:
            log=base/'timings.jsonl'
            if log.exists():
                assert time.time()-log.stat().st_mtime>=65
        folder.mkdir(exist_ok=True)
    else:
        assert (folder/'scores.json').is_file()
    with saved.single_owner(folder) if live else saved.nullcontext():
        ev.save(folder/'schedule.json',manifest)
        api=ev.Transport(folder,True)
        if live:
            api.client=saved.MeasuredClient(folder)
            assert len(api.client.request_counts) in (3, 4)
        results=saved.batch(api,'own-empty',jobs,lambda k:p.parse(api.call(jobs[k])))
        rows=[]
        for item in manifest['rows']:
            b,q=item['block'],item['q']
            v=None
            if item['status']=='compare':
                v=[[[results[b,q,s,j,o] for o in range(2)] for j in range(2)] for s in range(2)]
            rows.append(dict(**item,votes=v))
        if live:
            ev.save(folder/'scores.json',rows)
        assert rows==p.read(folder/'scores.json')
        print(json.dumps(report(rows)))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Use assertions')
    cli=argparse.ArgumentParser()
    cli.add_argument('archive',type=Path)
    cli.add_argument('private',type=Path)
    mode=cli.add_mutually_exclusive_group()
    for name in ('freeze','live','replay'):
        mode.add_argument('--'+name,action='store_true')
    run(**vars(cli.parse_args()))
