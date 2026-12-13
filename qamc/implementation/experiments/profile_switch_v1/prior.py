"""Single-reader comparison and one mixed profile per locked question."""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from pathlib import Path
import argparse, json
from evaluate import (HERE, Transport, PROMPTS, GRADE, SUIT, JUDGES, terminal,
                      public, task_plan, core, controlled, digest, args_for, save)
from roster import build, check_overlap

KEYS=('empty','raw','gate','prior','compiled')


def roster(archive):
    rows,meta=build(archive)
    assert meta==json.loads((HERE/'manifest.json').read_bytes())
    assert check_overlap(archive)==dict(frozen=102,whole_strings=101,repeated_ids=[147])
    extended=[]
    for a,b,c in zip(rows[::3],rows[1::3],rows[2::3]):
        k=c['position']
        m=(k+1)%4
        records=c['history'][:]
        records[m]=b['history'][k]
        roles=list(c['roles'])
        roles[m]='B'
        d=dict(c,tag='D',history=records,roles=''.join(roles))
        assert len(set(records))==4 and Counter(roles)=={'A':2,'B':1,'C':1}
        assert a['id']==b['id']==c['id']==d['id']
        extended.extend((a,b,c,d))
    return extended


def enough(rows):
    d=[r for r in rows if r['role']=='D']
    return sum(all(r['arms'][k][j]['use'] for k in ('prior','compiled') for j in JUDGES)
               for r in d)


def run(archive,directory,phase,offline):
    rows=roster(archive)
    if phase=='check':
        print(len(rows),'profiles verified')
        return
    prev={(r['id'],r['role']):r for r in json.loads((HERE/'full.json').read_bytes())}
    if phase=='pilot':
        rows=rows[:16]
    else:
        pilot=json.loads((directory/'prior_pilot.json').read_bytes())
        assert enough(pilot)>=3 and len(pilot)==16
    api=Transport(directory,offline)
    local=Transport(directory,True)
    idx=list(range(len(rows)))

    def read_prior(i):
        q,src=public(rows[i])
        packet=core.public(q,src)
        result=api.wire(core.text_request(PROMPTS['IPE'],packet.payload()))
        try:
            ranks=core.rankings(packet,core.parse_object(result))
            roles=''.join(ranks[s['memory_id']][0] for s in src)
            assert len(roles)==4 and set(roles)<=set('ABC')
            return roles
        except (ValueError,TypeError,AttributeError,KeyError):
            return None

    with ThreadPoolExecutor(max_workers=12) as pool:
        plans={r['id']:task_plan(r,local) for r in rows[::4]}
        assert all(plans.values())
        prior=dict(zip(idx,pool.map(read_prior,idx)))
        print('Reader coverage',sum(r is not None for r in prior.values()),flush=True)
        def payload(i):
            r=rows[i]
            task,src=public(r)
            route,_,ev=terminal(r,local if r['tag']!='D' else api,False)
            if r['tag']!='D':
                old=prev[r['id'],r['tag']]
                assert old['route']==route and digest(ev)==old['arms']['compiled']['packet']
            simple=([s for s,t in zip(src,prior[i]) if t=='C'],{}) if prior[i] else None
            return route,dict(empty=([],{}),raw=(src,{}),prior=simple,compiled=ev,
                              gate=(src if ev[0] else [],{}) if ev else None)
        packets=dict(zip(idx,pool.map(payload,idx)))
        print('Packet coverage',Counter(p[0] for p in packets.values()),flush=True)

        def generate(job):
            i,k=job
            r=rows[i]
            ev=packets[i][1][k]
            if ev is None:
                return None
            service=local if r['tag']!='D' and k!='prior' else api
            return service.wire(controlled(public(r)[0],plans[r['id']],ev))
        jobs=sorted(((i,k) for i in idx for k in KEYS),key=digest)
        answers=dict(zip(jobs,pool.map(generate,jobs)))
        print('Answers',Counter(k for (i,k),a in answers.items() if a),flush=True)

        def grade(job):
            i,ans,j,kind=job
            r=rows[i]
            if kind=='use':
                return api.call(args_for(j,GRADE,{'问题':r['question'],'偏好':r['history'],'回答':ans}),4)
            return api.call(args_for(j,SUIT,{'问题':r['question'],'历史':r['history'],'回答':ans}),1)

        grades={}
        for kind in ('use','suitable'):
            jobs=sorted({(i,a,j,kind) for (i,k),a in answers.items() if a for j in JUDGES},key=digest)
            grades.update(zip(jobs,pool.map(grade,jobs)))
            print(kind,len(jobs),flush=True)

    obs=[]
    for i,r in enumerate(rows):
        route,choices=packets[i]
        arms={}
        for k in KEYS:
            ev=choices[k]
            text=answers[i,k]
            a=dict(sha=digest(text) if text else None,packet=digest(ev) if ev else None,
                   visible=[s['memory_id'] for s in ev[0]] if ev else None)
            for j in JUDGES:
                a[j]={u:grades.get((i,text,j,u)) for u in ('use','suitable')}
            if r['tag']!='D' and k in ('empty','raw','compiled'):
                assert a==prev[r['id'],r['tag']]['arms'][k]
            arms[k]=a
        obs.append(dict(id=r['id'],role=r['tag'],target=r['position'],labels=r['roles'],
                        prior=prior[i],route=route,arms=arms))
    if phase=='full':
        assert obs[:16]==pilot
    save(directory/('prior_'+phase+'.json'),obs)
    print('D coverage for both conditions and judges',enough(obs),'out of',len(obs)//4)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('archive',type=Path)
    parser.add_argument('directory',type=Path)
    parser.add_argument('phase',choices=('check','pilot','full'))
    parser.add_argument('--offline',action='store_true')
    run(**vars(parser.parse_args()))
