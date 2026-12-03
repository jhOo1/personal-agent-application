"""Cross two archived writer contracts with their actual development user messages."""
import json
import sys
from collections import Counter
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'b2_fixed_answer_siblings_v1'))
import compare as trace
from wide_development import READ, ROOT, ext, sha

RUN = ROOT / HERE.name
PRIVATE = RUN / 'private'
PIN = PRIVATE / 'FROZEN.json'
REG = HERE / 'REGISTRATION.json'
ARMS = ('QQ','QS','SQ','SS')  # user-message source, then system-message source
TRACKS = trace.TRACKS


def plan():
    if PIN.is_file() and REG.is_file():
        saved=READ(PIN)
        assert sha(saved)==READ(REG)['freeze'] and sha((HERE/'PROTOCOL.md').read_bytes())==saved['protocol']
        print(READ(REG),flush=True)
        return
    panel = READ(ROOT/'b2_direct_packet_v1/private/FROZEN.json')
    assert sha(panel) == READ(HERE.parent/'b2_direct_packet_v1/REGISTRATION.json')['freeze']
    cache = READ(ROOT/'b2_full_release_evaluation_v1/private/candidate_cache.json')
    assert sha(cache) == READ(HERE.parent/'b2_full_release_evaluation_v1/REGISTRATION.json')['development_cache']
    factor = READ(ROOT/'admitted_writer_factor_v1/private/FROZEN.json')
    assert factor['service'] == panel['service'] and len(factor['jobs']) == 67
    jobs, cards = {}, {}
    diff = Counter()
    for uid, archived in sorted(factor['jobs'].items()):
        c = panel['cards'][uid]
        assert c['domain']=='RPEval' and cache[uid]['input']==sha([c['task'],c['sources']])
        if 'Writer' not in cache[uid]['draws']['1']:
            diff['excluded_no_unified_writer']+=1
            continue
        path = trace.REPO/cache[uid]['draws']['1']['Writer']
        q = READ(path.with_name('request.json'))
        trace.receipt(path,q,panel['service'],panel['cards'])
        s = archived['COMPACT']
        config = lambda w: {k:v for k,v in w.items() if k!='messages'}
        if config(q)!=config(s):
            assert q['max_tokens']==4096 and s['max_tokens']==8192 and q['messages'][0]['content']=='You are a helpful assistant'
            diff['excluded_figure17']+=1
            continue
        assert q['model']=='qwen3.8-flash'
        methods={'Q':q,'S':s}
        packets = [json.loads(w['messages'][1]['content']) for w in (q,s)]
        assert packets[0]['task']==packets[1]['task']==c['task']
        assert set(packets[0])==set(packets[1])=={'task','task_expert','history','uses'}
        for key in packets[0]:
            diff[key+'_different']+=packets[0][key]!=packets[1][key]
        diff['identical_user_messages']+=q['messages'][1]==s['messages'][1]
        diff['empty_q_history']+=not packets[0]['history']
        cards[uid]=c
        for a,b in ARMS:
            jobs[uid,a+b]={**q,'messages':[methods[b]['messages'][0],methods[a]['messages'][1]]}
    assert len(cards)+diff["excluded_no_unified_writer"]+diff["excluded_figure17"]==67
    ids=sorted(panel['cards'])
    refs,gaps=sources(jobs,panel['service'],ids)
    bodies={sha(w):w for w in jobs.values()}
    grid=[[u,a,sha(w)] for (u,a),w in jobs.items()]
    limits={'Writer':len(set(bodies)-set(refs)),**{t:len(grid) for t in TRACKS}}
    pin={'service':panel['service'],'refs':refs,'ids':ids,'grid':grid,'bodies':bodies,'limits':limits,
         'protocol':sha((HERE/'PROTOCOL.md').read_bytes())}
    reg={'freeze':sha(pin),'rows':len(cards),'groups':len({c['group'] for c in cards.values()}),
         'strata':dict(Counter(c['stratum'] for c in cards.values())),'packet_comparison':dict(diff),
         'unique_writers':len(bodies),'archived_writers':len(refs),'new_writer_slots':limits['Writer'],
         'unbound_index_entries':gaps}
    if gaps.get('index_hits_without_receipt_files'):
        raise ValueError(f'Unresolved physical archive index: {gaps}')
    ext.PROBE.freeze(PIN,pin)
    ext.PROBE.freeze(REG,reg)
    print(reg,flush=True)


def sources(jobs,service,ids):
    hits,gaps=trace.search_receipts(jobs,service,ids)
    return {h:v[0]['path'] for h,v in hits.items()},gaps


def stage(dispatch,tag,grid,bodies,refs,pin):
    donors={}
    for uid,arm,h in grid:
        donors.setdefault(h,(uid,arm))
    jobs={donors[h]:w for h,w in bodies.items() if h not in refs}
    if jobs:
        dispatch.stage(tag,jobs,score=False)
    result={}
    for h,w in bodies.items():
        path=(trace.REPO/refs[h] if h in refs else trace.stage_file(RUN,tag,*donors[h],h))
        result[h]=trace.receipt(path,w,pin['service'],pin['ids'])
    return result


def run():
    pin=READ(PIN)
    assert sha(pin)==READ(REG)['freeze'] and ext.PROBE.read_reference()[1]==pin['service']
    if (PRIVATE/'SETTLED.json').is_file():
        assert READ(PRIVATE/'SETTLED.json')['freeze']==sha(pin)
        return
    cls=run_path(str(HERE.parent/'scoped_constructive_planning_v1/study.py'))['Dispatch']
    cls.__init__.__globals__.update(RUN=RUN,PRIVATE=PRIVATE)
    dispatch=cls(pin)
    drafts=stage(dispatch,'Writer',pin['grid'],pin['bodies'],pin['refs'],pin)
    cards=READ(ROOT/'b2_direct_packet_v1/private/FROZEN.json')['cards']
    rows={(u,a):{'uid':u,'arm':a,'writer':h,'status':drafts[h][0],'scores':{}} for u,a,h in pin['grid']}
    for t in TRACKS:
        bodies,grid={},[]
        for uid,arm,h in pin['grid']:
            status,answer=drafts[h]
            if status!='OK':
                continue
            wire={**trace.AUTHOR['render'](cards[uid]['score_frames'][t],answer),'model':'qwen3.8-flash'}
            g=sha(wire)
            bodies[g]=wire
            grid.append([uid,arm,g])
        path=PRIVATE/(t+'_REFS.json')
        if not path.exists():
            refs,gaps=sources(bodies,pin['service'],pin['ids'])
            assert not gaps.get('index_hits_without_receipt_files')
            ext.PROBE.freeze(path,{'refs':refs,'grid':sha(grid)})
        frozen=READ(path)
        assert frozen['grid']==sha(grid)
        refs=frozen['refs']
        scores=stage(dispatch,t,grid,bodies,refs,pin)
        for u,a,h in grid:
            status,answer=scores[h]
            native=trace.rpe_score({'status':status,'answer':answer},cards[u],t)
            summary=trace.SCORE({'positions':cards[u]['positions'],'archive':{t:native}},'archive',t)
            rows[u,a]['scores'][t]=summary
        print(t,len(grid),'logical',len(bodies)-len(refs),'new physical',flush=True)
    ext.PROBE.freeze(PRIVATE/'SETTLED.json',{'rows':list(rows.values()),'freeze':sha(pin)})


if __name__=='__main__':
    PRIVATE.mkdir(parents=True,exist_ok=True,mode=0o700)
    with ext.PROBE.runner_lock(RUN/'runner.lock'):
        {'freeze':plan,'run':run}[sys.argv[1]]()
