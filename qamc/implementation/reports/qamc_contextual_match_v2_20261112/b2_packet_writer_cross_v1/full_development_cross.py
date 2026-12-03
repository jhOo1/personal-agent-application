"""Settle all original development assignments through the deployed generation entry point."""
from collections import Counter
import json
from pathlib import Path
import sys
from runpy import run_path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import trial as cross
sys.path.insert(0,str(HERE.parent/'b2_packet_state_policy_v1'))
from compact_terminal import generate_candidate, generate
from trial import READ, ROOT, trace, sha, ext
RUN=ROOT/(HERE.name+'_deployment')
PR=RUN/'private'
REG=HERE/'DEPLOYMENT_REGISTRATION.json'
PIN=PR/'FROZEN.json'


def stage_receipt(tag,path,wire,service,cards):
    owners=cards
    if tag=='ExtensionPlan':
        # The registered development cache reuses ten task-only plans owned by
        # another historical row. The callback then verifies the full task wire.
        owners=set(cards)|{READ(path)['unit']['root_id']}
    return trace.receipt(path,wire,service,owners)


def prepare():
    panel=READ(ROOT/'b2_direct_packet_v1/private/FROZEN.json')
    cache=READ(ROOT/'b2_full_release_evaluation_v1/private/candidate_cache.json')
    assert sha(panel)==READ(HERE.parent/'b2_direct_packet_v1/REGISTRATION.json')['freeze']
    assert sha(cache)==READ(HERE.parent/'b2_full_release_evaluation_v1/REGISTRATION.json')['development_cache']
    xp=READ(cross.PIN)
    assert sha(xp)==READ(cross.REG)['freeze'] and xp['service']==panel['service']
    systems={xp['bodies'][h]['messages'][0]['content'] for u,a,h in xp['grid'] if a=='QS'}
    assert len(systems)==1
    candidates={}
    controls={}
    for u,c in panel['cards'].items():
        assert cache[u]['input']==sha([c['task'],c['sources']])
        records={}
        for tag,ref in cache[u]['draws']['1'].items():
            if tag.startswith('grade/'):
                continue
            path=trace.REPO/ref
            wire=READ(path.with_name('request.json'))
            status,answer=stage_receipt(tag,path,wire,panel['service'],panel['cards'])
            records[tag]=(wire,{'status':status,'answer':answer})
        def original(tag,wire):
            archived,reply=records[tag]
            assert wire==archived
            return reply
        base=generate.generate(c['task'],c['sources'],original)
        controls[u]=base
        def collect(tag,wire):
            if tag=='Writer' and records[tag][0]!=wire:
                candidates[u]=wire
                return {'status':'OK','answer':'Pending development draw.'}
            return original(tag,wire)
        provisional=generate_candidate(c['task'],c['sources'],collect,next(iter(systems)))
        if u not in candidates:
            assert provisional==base
    assert len(candidates)==73 and len(controls)==216
    refs,gaps=cross.sources(candidates,panel['service'],panel['cards'])
    assert not gaps.get('index_hits_without_receipt_files')
    bodies={sha(w):w for w in candidates.values()}
    pin={'service':panel['service'],'ids':sorted(panel['cards']),'compact':next(iter(systems)),
         'refs':refs,'grid':[[u,'DEPLOY',sha(w)] for u,w in candidates.items()],
         'bodies':bodies,'limits':{'Writer':len(set(bodies)-set(refs)),**{t:len(candidates) for t in trace.TRACKS}},
         'protocol':sha((HERE/'REGRESSION_PROTOCOL.md').read_bytes()),'base':sha(controls)}
    return pin,controls,panel['cards'],cache


def main():
    action=sys.argv[1]
    if action=='freeze':
        if PIN.is_file() and REG.is_file():
            saved=READ(PIN)
            assert sha(saved)==READ(REG)['freeze'] and sha((HERE/'REGRESSION_PROTOCOL.md').read_bytes())==saved['protocol']
            print(READ(REG),flush=True)
            return
        pin,_,_,_=prepare()
        ext.PROBE.freeze(PIN,pin)
        ext.PROBE.freeze(REG,{'freeze':sha(pin),'allocated':216,'affected':len(pin['grid']),
                              'previous_exact_writers':len(pin['refs']),'undispatched_writers':pin['limits']['Writer']})
        print(READ(REG),flush=True)
        return
    assert action=='run' and (cross.PRIVATE/'SETTLED.json').is_file()
    pin=READ(PIN)
    assert sha(pin)==READ(REG)['freeze'] and ext.PROBE.read_reference()[1]==pin['service']
    if (PR/'SETTLED.json').is_file():
        assert READ(PR/'SETTLED.json')['freeze']==sha(pin)
        return
    cls=run_path(str(HERE.parent/'scoped_constructive_planning_v1/study.py'))['Dispatch']
    cls.__init__.__globals__.update(RUN=RUN,PRIVATE=PR)
    dispatch=cls(pin)
    cross.RUN=RUN
    drafts=cross.stage(dispatch,'Writer',pin['grid'],pin['bodies'],pin['refs'],pin)
    panel=READ(ROOT/'b2_direct_packet_v1/private/FROZEN.json')
    cards=panel['cards']
    cache=READ(ROOT/'b2_full_release_evaluation_v1/private/candidate_cache.json')
    altered={u:h for u,a,h in pin['grid']}
    controls,outputs={},{}
    scores={}
    for u,c in cards.items():
        records={}
        refs=cache[u]['draws']['1']
        for tag,ref in refs.items():
            if tag.startswith('grade/'):
                continue
            path=trace.REPO/ref
            w=READ(path.with_name('request.json'))
            status,answer=stage_receipt(tag,path,w,pin['service'],cards)
            records[tag]=(w,{'status':status,'answer':answer})
        def request(tag,wire):
            assert records[tag][0]==wire
            return records[tag][1]
        base=generate.generate(c['task'],c['sources'],request)
        controls[u]=base
        def route(tag,wire):
            if tag=='Writer' and u in altered:
                assert sha(wire)==altered[u]
                state,raw=drafts[altered[u]]
                return {'status':state,'answer':raw}
            return request(tag,wire)
        out=generate_candidate(c['task'],c['sources'],route,pin['compact'])
        outputs[u]=out
        if u not in altered:
            assert out==base
        if c['domain']!='RPEval':
            assert u not in altered
            continue
        scores[u]={'base':{},'candidate':{}}
        for t in trace.TRACKS:
            ref=refs.get('grade/'+t+'/'+t)
            if base['status']=='OK' and ref:
                path=trace.REPO/ref
                w={**trace.AUTHOR['render'](c['score_frames'][t],base['answer']),'model':'qwen3.8-flash'}
                status,raw=trace.receipt(path,w,pin['service'],cards)
                scores[u]['base'][t]=native(status,raw,c,t)
            if out['answer']==base['answer']:
                scores[u]['candidate'][t]=scores[u]['base'].get(t)
    assert sha(controls)==pin['base']
    for t in trace.TRACKS:
        jobs={}
        for u in altered:
            out=outputs[u]
            if out['status']=='OK' and out['answer']!=controls[u]['answer']:
                jobs[u]={**trace.AUTHOR['render'](cards[u]['score_frames'][t],out['answer']),'model':'qwen3.8-flash'}
        path=PR/(t+'_REFS.json')
        if not path.exists():
            refs,gaps=cross.sources(jobs,pin['service'],cards)
            assert not gaps.get('index_hits_without_receipt_files')
            ext.PROBE.freeze(path,{'refs':refs,'jobs':sha(jobs)})
        saved=READ(path)
        assert saved['jobs']==sha(jobs)
        reply=cross.stage(dispatch,t,[[u,'DEPLOY',sha(w)] for u,w in jobs.items()],
                          {sha(w):w for w in jobs.values()},saved['refs'],pin)
        for u,w in jobs.items():
            status,raw=reply[sha(w)]
            scores[u]['candidate'][t]=native(status,raw,cards[u],t)
        print(t,len(jobs),len(set(sha(w) for w in jobs.values())-set(saved['refs'])),flush=True)
    ext.PROBE.freeze(PR/'SETTLED.json',{'scores':scores,'changed_text':[u for u in altered if outputs[u]['answer']!=controls[u]['answer']],
                                      'statuses':{u:outputs[u]['status'] for u in outputs},'freeze':sha(pin)})


def native(status,raw,card,t):
    parsed=trace.rpe_score({'status':status,'answer':raw},card,t)
    return trace.SCORE({'positions':card['positions'],'archive':{t:parsed}},'archive',t)


if __name__=='__main__':
    PR.mkdir(parents=True,exist_ok=True,mode=0o700)
    with ext.PROBE.runner_lock(RUN/'runner.lock'):
        main()
