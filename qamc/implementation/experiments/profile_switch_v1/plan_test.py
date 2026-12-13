"""Replay the frozen writer inputs. See PLAN_TEST.md. Requests are cached outside Git."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock
import json

from evaluate import (Transport, JUDGES, public, terminal, task_plan, controlled,
                      digest, args_for, GRADE, SUIT, save, HERE)
from prior import roster

KEYS = ('empty', 'raw', 'prior', 'compiled')
FIELDS = ('use', 'suitable')


def prepare(archive, old):
    records = roster(archive)
    obs = json.loads((HERE/'prior_full.json').read_bytes())
    assert len(records) == len(obs) == 80
    prepared = []
    local = Transport(old, True)
    plans = {r['id']: task_plan(r, local) for r in records[::4]}
    assert len(plans) == 20 and all(plans.values())
    for r,o in zip(records,obs):
        assert (r['id'],r['tag'],r['roles']) == (o['id'],o['role'],o['labels'])
        task,src = public(r)
        action,_,ev = terminal(r,local,False)
        assert action == o['route'] and len(o['prior']) == 4
        prior = [s for s,t in zip(src,o['prior']) if t=='C']
        evidence = dict(empty=([],{}),raw=(src,{}),prior=(prior,{}),compiled=ev)
        plan = plans[r['id']]
        old_answers = {}
        for k,v in evidence.items():
            a = o['arms'][k]
            assert digest(v) == a['packet']
            wire = controlled(task,plan,v)
            old_answers[k] = local.wire(wire)
            assert digest(old_answers[k]) == a['sha']
            bare = controlled(task,None,v)
            before = json.loads(wire['messages'][1]['content'])
            assert before['task_expert'] == plan
            before['task_expert'] = None
            assert before == json.loads(bare['messages'][1]['content'])
            assert wire['messages'][0] == bare['messages'][0]
            assert {**wire,'messages':None} == {**bare,'messages':None}
        strip = (ev[0],{})
        same = next((k for k,v in evidence.items() if digest(v)==digest(strip)),None)
        assert bool(any(ev[1].values())) == (digest(strip)!=digest(ev))
        prepared.append((r,o,plan,evidence,old_answers,strip,same))
    assert sum(t[-1] is None for t in prepared)==9
    assert sum(any(t[3]['compiled'][1].values()) for t in prepared)==26
    return prepared


def grade_request(api,r,answer,j,kind):
    if kind=='use':
        return api.call(args_for(j,GRADE,{'问题':r['question'],'偏好':r['history'],'回答':answer}),4)
    return api.call(args_for(j,SUIT,{'问题':r['question'],'历史':r['history'],'回答':answer}),1)


def compact(arm, answer):
    return dict(sha=arm['sha'], length=len(answer), **{j:arm[j] for j in JUDGES})


def valid(arm):
    return bool(arm['sha'] and all(arm[j][h] is not None for j in JUDGES for h in FIELDS))


class Followup(Transport):
    """Same client settings as the earlier run. Stop on repeated service failures."""
    def __init__(self,root,offline):
        super().__init__(root,offline)
        self.failures = 0
        self.lock = Lock()
        self.limit = 1450

    def call(self,args,size=None):
        with self.lock:
            if self.failures >= 6:
                raise RuntimeError('Repeated failures. Inspect transport before resuming.')
            if self.client and sum(self.client.request_counts)>=self.limit:
                raise RuntimeError('Local call ceiling reached.')
        answer = super().call(args,size)
        with self.lock:
            self.failures = self.failures + 1 if not answer else 0
        return answer


def recover(prepared,api):
    # Keep historical grades intact even when a new rating is available.
    todo = {}
    for i,(r,o,_,_,old,_,_) in enumerate(prepared):
        for k in KEYS:
            for j in JUDGES:
                for h in FIELDS:
                    if o['arms'][k][j][h] is None:
                        todo[i,old[k],j,h] = k
    assert len(todo)==2
    data = []
    for (i,ans,j,h),k in todo.items():
        r = prepared[i][0]
        assert j=='glm-5.3-flash'
        value = grade_request(api,r,ans,j,h)
        data.append(dict(id=r['id'],role=r['tag'],key=k,sha=digest(ans),judge=j,
                         endpoint=h,value=value))
    return data


def sample(prepared,api,keys,rows):
    def write(job):
        i,k = job
        r,_,plan,ev,_,strip,_ = prepared[i]
        v = strip if k=='stripped' else ev[k]
        return api.wire(controlled(public(r)[0],plan if k=='stripped' else None,v))

    def mark(job):
        i,a,j,h = job
        return grade_request(api,prepared[i][0],a,j,h)

    def status(name):
        print(name, 'new dispatches', api.client.request_counts if api.client else 0,
              'cache files',len(list(api.root.glob('*.json'))),flush=True)

    with ThreadPoolExecutor(max_workers=12) as pool:
        jobs = sorted(((i,k) for i in rows for k in keys),key=digest)
        answers = dict(zip(jobs,pool.map(write,jobs)))
        status('Writer complete')
        marks = {}
        for h in FIELDS:
            batch = sorted({(i,a,j,h) for (i,k),a in answers.items() if a for j in JUDGES},key=digest)
            marks.update(zip(batch,pool.map(mark,batch)))
            status('Graded '+h)
    out = {}
    for (i,k),a in answers.items():
        obs = dict(sha=digest(a) if a else None,length=len(a or ''))
        for j in JUDGES:
            obs[j] = {h:marks.get((i,a,j,h)) for h in FIELDS}
        out[i,k] = obs
    return out


def run(archive,old,directory,phase,offline):
    assert old.resolve()!=directory.resolve()
    prep = prepare(archive,old)
    missing = [i for i,v in enumerate(prep) if v[-1] is None]
    print('80 profiles and 320 archived inputs replayed. 9 use-list controls needed.',flush=True)
    if phase=='check':
        return
    api = Followup(directory,offline)
    if phase=='lists':
        save(directory/'recovered.json',recover(prep,api))
        first = sample(prep,api,('stripped',),missing[:3])
        n = sum(map(valid,first.values()))
        print('Use-list pilot',n,'of 3 fully rated',flush=True)
        assert n>=2
        rest = sample(prep,api,('stripped',),missing[3:])
        controls = {**first,**rest}
        result = []
        for i,(r,o,_,_,old_a,strip,same) in enumerate(prep):
            ctl = controls[i,'stripped'] if same is None else compact(o['arms'][same],old_a[same])
            affected = digest(strip)!=o['arms']['compiled']['packet']
            result.append(dict(id=r['id'],role=r['tag'],affected=affected,
                               matched=same,packet=digest(strip),stripped=ctl,
                               lengths={k:len(old_a[k]) for k in KEYS}))
        save(directory/'lists.json',result)
        print('Control coverage',sum(valid(v['stripped']) for v in result),flush=True)
        return
    assert phase in ('pilot','full')
    pilotfile = directory/'noplan_pilot.json'
    if phase=='full':
        pilot = json.loads(pilotfile.read_bytes())
        assert len(pilot)==16 and covered(pilot)>=14
    rows = range(16 if phase=='pilot' else 80)
    new = sample(prep,api,KEYS,rows)
    result = []
    for i in rows:
        r,o,_,_,_,_,_ = prep[i]
        result.append(dict(id=r['id'],role=r['tag'],labels=r['roles'],
                           arms={k:new[i,k] for k in KEYS}))
    if phase=='full':
        assert result[:16]==pilot
    save(directory/('noplan_'+phase+'.json'),result)
    print('Complete profiles',covered(result),'/',len(result),flush=True)
    if phase=='pilot':
        assert covered(result)>=14


def covered(rows):
    return sum(all(valid(r['arms'][k]) for k in KEYS) for r in rows)


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('archive',type=Path)
    p.add_argument('old',type=Path)
    p.add_argument('directory',type=Path)
    p.add_argument('phase',choices=['check','lists','pilot','full'])
    p.add_argument('--offline',action='store_true')
    run(**vars(p.parse_args()))
