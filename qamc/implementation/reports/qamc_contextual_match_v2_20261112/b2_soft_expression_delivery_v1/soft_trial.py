"""Enroll through the normal deployment path; generate and grade only new requests."""
from pathlib import Path
from runpy import run_path
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'b2_packet_writer_cross_v1'))
import trial as cross
sys.path.insert(0,str(HERE.parent/'b2_packet_state_policy_v1'))
from full_development_cross import stage_receipt, native
from compact_terminal import generate_candidate
from soft_guidance import deliver, rewrite
from trial import READ, ROOT, sha, trace, ext

RUN = ROOT/HERE.name
PR = RUN/'private'
PIN = PR/'FROZEN.json'
REG = HERE/'REGISTRATION.json'
DEP = ROOT/'b2_packet_writer_cross_v1_deployment'
MODES = ('TARGET','COUNT')

def sources():
    p = READ(ROOT/'b2_direct_packet_v1/private/FROZEN.json')
    cache = READ(ROOT/'b2_full_release_evaluation_v1/private/candidate_cache.json')
    d = READ(DEP/'private/FROZEN.json')
    assert sha(p)==READ(HERE.parent/'b2_direct_packet_v1/REGISTRATION.json')['freeze']
    assert sha(cache)==READ(HERE.parent/'b2_full_release_evaluation_v1/REGISTRATION.json')['development_cache']
    assert sha(d)==READ(HERE.parent/'b2_packet_writer_cross_v1/DEPLOYMENT_REGISTRATION.json')['freeze']
    assert p['service']==d['service'] and set(p['cards'])==set(d['ids'])
    return p,cache,d

def through_entry(p,cache,d,results=None):
    previous = {u:h for u,a,h in d['grid']}
    jobs, out = {},{}
    for u,c in p['cards'].items():
        cached = {}
        for stage,ref in cache[u]['draws']['1'].items():
            if stage.startswith('grade/'):
                continue
            path = trace.REPO/ref
            wire = READ(path.with_name('request.json'))
            state,answer = stage_receipt(stage,path,wire,p['service'],p['cards'])
            cached[stage] = (wire,{'status':state,'answer':answer})
        if u in previous:
            h = previous[u]
            path = trace.REPO/d['refs'][h] if h in d['refs'] else trace.stage_file(DEP,'Writer',u,'DEPLOY',h)
            wire = d['bodies'][h]
            state,answer = trace.receipt(path,wire,p['service'],d['ids'])
            cached['Writer'] = (wire,{'status':state,'answer':answer})
        def unchanged(stage,w):
            wire,reply = cached[stage]
            assert wire==w
            return reply
        base = generate_candidate(c['task'],c['sources'],unchanged)
        for m in MODES:
            def callback(stage,w):
                if stage=='Writer' and cached[stage][0]!=w:
                    assert u in previous and w==rewrite(cached[stage][0],m)
                    jobs[u,m]=w
                    status,answer = ('OK','pending') if results is None else results[sha(w)]
                    return {'status':status,'answer':answer}
                return unchanged(stage,w)
            value=deliver(c['task'],c['sources'],callback,m)
            if (u,m) in jobs:
                out[u,m]=value
            else:
                assert value==base
    return jobs,out

def freeze():
    p,cache,d=sources()
    jobs,_=through_entry(p,cache,d)
    grid=[[u,m,sha(w)] for (u,m),w in jobs.items()]
    bodies={sha(w):w for w in jobs.values()}
    refs,gaps=cross.sources(bodies,p['service'],p['cards'])
    assert not gaps.get('index_hits_without_receipt_files')
    pin={'grid':grid,'bodies':bodies,'refs':refs,'service':p['service'],'ids':sorted(p['cards']),
         'limits':{'Writer':len(bodies)-len(refs),**{t:len(grid) for t in trace.TRACKS}},
         'protocol':sha((HERE/'PROTOCOL.md').read_bytes()),'policy':sha((HERE/'soft_guidance.py').read_bytes())}
    ext.PROBE.freeze(PIN,pin)
    ext.PROBE.freeze(REG,{'freeze':sha(pin),'eligible':len(jobs)//2,'unique':len(bodies),'archive_hits':len(refs),
                          'different':sum(jobs[u,m]!=jobs[u,'COUNT'] for u,m in jobs if m=='TARGET')})

def run():
    p,cache,d=sources()
    pin=READ(PIN)
    assert sha(pin)==READ(REG)['freeze'] and sha((HERE/'soft_guidance.py').read_bytes())==pin['policy']
    assert sha((HERE/'PROTOCOL.md').read_bytes())==pin['protocol'] and ext.PROBE.read_reference()[1]==pin['service']
    cls=run_path(str(HERE.parent/'scoped_constructive_planning_v1/study.py'))['Dispatch']
    cls.__init__.__globals__.update(RUN=RUN,PRIVATE=PR)
    cross.RUN=RUN
    dispatch=cls(pin)
    replies=cross.stage(dispatch,'Writer',pin['grid'],pin['bodies'],pin['refs'],pin)
    jobs,answers=through_entry(p,cache,d,replies)
    assert [[u,m,sha(w)] for (u,m),w in jobs.items()]==pin['grid']
    scores={u:{m:{} for m in MODES} for u,m in jobs}
    for t in trace.TRACKS:
        bodies,grid={},[]
        for (u,m),out in answers.items():
            if out['status']=='OK':
                w={**trace.AUTHOR['render'](p['cards'][u]['score_frames'][t],out['answer']),'model':'qwen3.8-flash'}
                bodies[sha(w)]=w
                grid.append([u,m,sha(w)])
        path=PR/(t+'_REFS.json')
        if not path.exists():
            refs,gaps=cross.sources(bodies,p['service'],p['cards'])
            assert not gaps.get('index_hits_without_receipt_files')
            ext.PROBE.freeze(path,{'refs':refs,'grid':sha(grid)})
        saved=READ(path)
        assert saved['grid']==sha(grid)
        grades=cross.stage(dispatch,t,grid,bodies,saved['refs'],pin)
        for u,m,h in grid:
            scores[u][m][t]=native(*grades[h],p['cards'][u],t)
    ext.PROBE.freeze(PR/'SETTLED.json',{'freeze':sha(pin),'scores':scores})

if __name__=='__main__':
    PR.mkdir(parents=True,exist_ok=True,mode=0o700)
    with ext.PROBE.runner_lock(RUN/'runner.lock'):
        {'freeze':freeze,'run':run}[sys.argv[1]]()
