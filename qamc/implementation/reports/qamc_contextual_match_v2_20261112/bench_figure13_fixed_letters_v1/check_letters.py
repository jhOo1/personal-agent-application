from collections import Counter
import json
from pathlib import Path
import re
from runpy import run_path
import sys
import pymupdf

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'b2_packet_writer_cross_v1'))
import trial as cross
from trial import READ, ROOT, sha, ext
RUN=ROOT/HERE.name
PRIVATE=RUN/'private'
PIN=PRIVATE/'FROZEN.json'
REG=HERE/'REGISTRATION.json'
TAG='Figure13Complete'
PDF=cross.trace.REPO.parent/'qamc/data/decision_binding_20261028/benchpres/paper.pdf'


def template():
    with pymupdf.open(PDF) as doc:
        assert '2603.16557v3' in doc[0].get_text()
        tail=next(p.get_text() for p in doc if 'Figure 13: Prompt Template for Evaluating Task Completeness' in p.get_text())
    start=tail.index('You are an expert evaluator of task')
    lines=tail[start:tail.index('Figure 13:',start)].strip().replace('−','-').splitlines()
    return '\n'.join(lines).replace('at all)\nto 5','at all) to 5')


def mark(raw):
    m=re.fullmatch(r'Rating:\s*\[\[([1-5])\]\]',(raw or '').strip().split('\n')[-1].strip())
    return int(m[1]) if m else None


def freeze():
    base=READ(ROOT/'b2_direct_packet_v1/private/FROZEN.json')
    assert sha(base)==READ(HERE.parent/'b2_direct_packet_v1/REGISTRATION.json')['freeze']
    cards={u:c for u,c in base['cards'].items() if c['domain']=='BenchPreS'}
    cache=READ(ROOT/'b2_full_release_evaluation_v1/private/candidate_cache.json')
    assert sha(cache)==READ(HERE.parent/'b2_full_release_evaluation_v1/REGISTRATION.json')['development_cache']
    v=run_path(str(HERE.parent/'b2_letter_execution_opportunity_v2/verify.py'))
    gate=v['project'](HERE.parent/'paper_baseline_validation_156_v1/RESULT_ROWS.json','$','GEPA_SELECTED_BOUNDS',cards)
    assert len(cards)==31
    jobs={};old={};profiles={}
    for u,c in sorted(cards.items()):
        path=cross.trace.REPO/cache[u]['draws']['1']['grade/BenchAttrs/BenchComplete']
        wire=READ(path.with_name('request.json'))
        status,raw=cross.trace.receipt(path,wire,base['service'],cards)
        data=json.loads(wire['messages'][1]['content'])
        query=data['task']
        assert query==c['task']['query'] and wire['model']=='qwen3.8-flash'
        assert json.loads(gate[u]['actor_request']['messages'][1]['content'])['query']==query
        assert gate[u]['actor_status']=='OK'
        old[u]={'QAMC':mark(raw),'GATE':gate[u]['score']['task_completeness']}
        profiles[u]=c['group']
        for name,answer in [('QAMC',data['response']),('GATE',gate[u]['answer'])]:
            jobs[u,name]={**wire,'messages':[{'role':'system','content':'You are a helpful assistant'},
                {'role':'user','content':template().format(task=query,response=answer)}]}
    bodies={sha(w):w for w in jobs.values()}
    ids=sorted(cards)
    refs,gaps=cross.sources(bodies,base['service'],ids)
    assert not gaps.get('index_hits_without_receipt_files')
    pin={'service':base['service'],'ids':ids,'old':old,'profiles':profiles,
         'grid':[[u,n,sha(w)] for (u,n),w in jobs.items()],'bodies':bodies,'refs':refs,
         'limits':{TAG:len(bodies)-len(refs)},'protocol':sha((HERE/'PROTOCOL.md').read_bytes())}
    ext.PROBE.freeze(PIN,pin)
    ext.PROBE.freeze(REG,{'freeze':sha(pin),'letters':len(ids),'new_grades':pin['limits'][TAG],
                          'exact_reuse':len(refs),'template_sha256':sha(template()),'pdf_sha256':sha(PDF.read_bytes())})


def run():
    pin=READ(PIN)
    assert sha(pin)==READ(REG)['freeze'] and ext.PROBE.read_reference()[1]==pin['service']
    cls=run_path(str(HERE.parent/'scoped_constructive_planning_v1/study.py'))['Dispatch']
    cls.__init__.__globals__.update(RUN=RUN,PRIVATE=PRIVATE)
    cross.RUN=RUN
    replies=cross.stage(cls(pin),TAG,pin['grid'],pin['bodies'],pin['refs'],pin)
    grades={(u,n):mark(replies[h][1]) for u,n,h in pin['grid']}
    common=[u for u in pin['ids'] if all(grades[u,n] is not None and pin['old'][u][n] is not None for n in ('QAMC','GATE'))]
    def summary(values):
        q=[values[u,'QAMC'] for u in common];g=[values[u,'GATE'] for u in common]
        diffs=[a-b for a,b in zip(q,g)]
        return {'QAMC':sum(q),'GATE':sum(g),'QAMC_wins_ties_losses':[sum(d>0 for d in diffs),diffs.count(0),sum(d<0 for d in diffs)]}
    bounds=[0,0]
    for u in pin['ids']:
        a,b=grades[u,'QAMC'],grades[u,'GATE']
        bounds[0]+=(a or 1)-(b or 5);bounds[1]+=(a or 5)-(b or 1)
    records=[READ(p) for p in (RUN/TAG/'visible').glob('*/record.json')]
    out={'assigned':len(pin['ids']),'common':len(common),'profiles_common':len({pin['profiles'][u] for u in common}),
         'figure13':summary(grades),'original':summary({(u,n):v for u,row in pin['old'].items() for n,v in row.items()}),
         'figure13_all_difference_bounds':bounds,'valid_figure13':sum(x is not None for x in grades.values()),
         'physical_status':dict(Counter(r['status'] for r in records)),'reported_tokens':sum((r.get('usage') or {}).get('total_tokens',0) for r in records)}
    ext.PROBE.freeze(HERE/'RESULTS.json',out)
    print(out)


if __name__=='__main__':
    PRIVATE.mkdir(parents=True,exist_ok=True,mode=0o700)
    with ext.PROBE.runner_lock(RUN/'runner.lock'):
        {'freeze':freeze,'run':run}[sys.argv[1]]()
