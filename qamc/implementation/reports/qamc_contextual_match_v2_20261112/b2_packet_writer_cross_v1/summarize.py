"""Tabulate the archived factorial; aggregate results contain no task identifiers or text."""
from collections import Counter
from pathlib import Path
from statistics import median
import json

HERE = Path(__file__).resolve().parent
RUNS = HERE.parents[2]/'runs'/HERE.parent.name
RUN = RUNS/HERE.name
read = lambda p: json.loads(p.read_bytes())
cards = read(RUNS/'b2_direct_packet_v1/private/FROZEN.json')['cards']
pin = read(RUN/'private/FROZEN.json')
settled = read(RUN/'private/SETTLED.json')
assert settled['freeze']==read(HERE/'REGISTRATION.json')['freeze']
rows={(r['uid'],r['arm']):r for r in settled['rows']}
uids=sorted({u for u,a in rows})
arms=('QQ','QS','SQ','SS')
tracks=('DetailedJudge','Figure14Judge')
assert len(rows)==len(uids)*len(arms)==256
def mark(u,a,t):
    return rows[u,a]['scores'].get(t)
def bound(u,a,t):
    s=mark(u,a,t)
    return (s['matched'],s['matched']) if s else (0,cards[u]['positions'])
def group_delta(selected,a,b,t):
    grouped=Counter()
    for u in selected:
        grouped[cards[u]['group']]+=mark(u,a,t)['matched']-mark(u,b,t)['matched']
    total=sum(grouped.values())
    diffs=[total-v for v in grouped.values()]
    return {'groups':len(grouped),'net':total,'omit_one_group':[min(diffs),max(diffs)] if diffs else None}

common=[u for u in uids if all(mark(u,a,t) is not None for a in arms for t in tracks)]
def cohort(selected):
    summary={'rows':len(selected),'groups':len({cards[u]['group'] for u in selected}),
             'positions':sum(cards[u]['positions'] for u in selected),'arms':{}}
    for a in arms:
        val={'double_exact':sum(all(mark(u,a,t)['exact'] for t in tracks) for u in selected)}
        for t in tracks:
            val[t]={'match':sum(mark(u,a,t)['matched'] for u in selected),
                    'exact':sum(mark(u,a,t)['exact'] for u in selected)}
            for m in ('OPB','UPB','FM','LF','VG'):
                complete=[u for u in selected if all(m in mark(u,b,t)['metrics'] for b in arms)]
                if complete:
                    val[t][m]={'n':len(complete),'sum':sum(mark(u,a,t)['metrics'][m] for u in complete)}
        summary['arms'][a]=val
    return summary

overall=cohort(common)
strata={k:cohort([u for u in common if cards[u]['stratum']==k]) for k in sorted({cards[u]['stratum'] for u in uids})}
contrasts={}
for a,b in [('QS','QQ'),('SS','SQ'),('SQ','QQ'),('SS','QS'),('SS','QQ')]:
    contrasts[a+'-'+b]={}
    for t in tracks:
        low=high=0
        for u in uids:
            if rows[u,a]['writer']==rows[u,b]['writer']:
                continue
            left,right=bound(u,a,t),bound(u,b,t)
            low+=left[0]-right[1]
            high+=left[1]-right[0]
        contrasts[a+'-'+b][t]={**group_delta(common,a,b,t),'all_assigned_bounds':[low,high]}

history_part={}
for u in common:
    packets=[json.loads(pin['bodies'][rows[u,a]['writer']]['messages'][1]['content']) for a in ('QQ','SQ')]
    key='different_history' if packets[0]['history']!=packets[1]['history'] else (
        'identical_packet' if packets[0]==packets[1] else 'same_history_changed_guidance')
    history_part.setdefault(key,[]).append(u)
cost={}
for tag in ('Writer',*tracks):
    counts=Counter()
    usage=0
    for path in (RUN/tag/'visible').glob('*/record.json'):
        rec=read(path)
        counts[rec['status']]+=1
        amount=(rec.get('usage') or {}).get('total_tokens')
        if amount is None: counts['unknown_usage']+=1
        else: usage+=amount
    cost[tag]={'physical_requests':sum(v for k,v in counts.items() if k!='unknown_usage'),
               'status':dict(counts),'reported_tokens':usage}
out={'assigned':len(uids),'overall':overall,'strata':strata,'contrasts':contrasts,
     'packet_groups':{k:cohort(v) for k,v in history_part.items()},'new_receipts':cost}
# Link archived external scores by the original sorted development order, validating
# task-family, full-input equivalence and item dimensions before taking any score.
reference=read(HERE.parent/'b2_same_task_delivery_v1/PAIRED_ROWS.json')
rpe={u:c for u,c in cards.items() if c['domain']=='RPEval'}
families,inputs,lookup={},{},{}
for (u,c),r in zip(sorted(rpe.items()),reference,strict=True):
    task=json.dumps(c['task'],sort_keys=True)
    inp=json.dumps([c['task'],c['sources']],sort_keys=True)
    signature=(families.setdefault(task,len(families)+1),inputs.setdefault(inp,len(inputs)+1),c['stratum'],c['positions'])
    assert signature==(r['family'],r['input_group'],r['stratum'],r['positions'])
    lookup[u]=r['scores']
baselines=('CONSENSUS_EMPTY_NATIVE','DIET_COUNT','RPR_PAPER_FULL','RELEASED_MEMADAPTER')
matched=[u for u in common if all(None not in lookup[u][a] for a in baselines)]
out['reference_comparison']={'rows':len(matched),'positions':sum(cards[u]['positions'] for u in matched),
    'contracts':cohort(matched)['arms'],
    'archive':{a:[sum(lookup[u][a][i] for u in matched) for i in range(2)] for a in baselines}}
out['actor_statuses']={a:dict(Counter(rows[u,a]['status'] for u in uids)) for a in arms}
out['uses_differ']={k:sum(json.loads(pin['bodies'][rows[u,'QQ']['writer']]['messages'][1]['content'])['uses'].get(k)
                       != json.loads(pin['bodies'][rows[u,'SQ']['writer']]['messages'][1]['content'])['uses'].get(k)
                       for u in uids) for k in ('influence','expression','grounding')}
# Bind the actual returned text, including any alternate first draw from the same wire.
new_paths={read(p)['request_sha256']:p for p in (RUN/'Writer/visible').glob('*/record.json')}
def answer_at(p):
    return read(p.with_name('response.json'))['answer'] if read(p)['status']=='OK' else None
def delivered(h):
    p=HERE.parents[2]/pin['refs'][h] if h in pin['refs'] else new_paths[h]
    assert read(p)['request_sha256']==h
    return answer_at(p)
answers={h:delivered(h) for h in pin['bodies']}
out['median_chars_on_complete_rows']={a:median(len(answers[rows[u,a]['writer']]) for u in common) for a in arms}
cache=read(RUNS/'b2_full_release_evaluation_v1/private/candidate_cache.json')
originals={x['uid']:x['answer'] for x in read(RUNS/'admitted_writer_factor_v1/private/SETTLED.json')['rows']
           if x['method']=='COMPACT'}
out['same_raw_answer_as_original_draw']={
    'QQ':sum(answers[rows[u,'QQ']['writer']]==answer_at(HERE.parents[2]/cache[u]['draws']['1']['Writer']) for u in uids),
    'SS':sum(answers[rows[u,'SS']['writer']]==originals[u] for u in uids)}
print(json.dumps(out,indent=2,ensure_ascii=False))
