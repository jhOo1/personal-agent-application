"""Reconcile physical receipts and comparable final answers. Does not contact a model."""
from collections import Counter
from pathlib import Path
import json
import sys

from open_contract import (GRADES, HERE, INC, SHORT, COMPACT, ORDINARY, TREAT, PRIVATE, RUN,
                           ROOT, READ, archived, grade_jobs, make_row, overview, sha)
from receipts import history, receipt
from summarize_release import cells_for, metrics
from wide_summary import paired_source_robustness


def verify(pin, done):
    if sha(pin)!=done['freeze']:
        raise ValueError('Frozen assignment mismatch')
    physical=[]
    writers={}
    grades={}
    for path in RUN.glob('*/visible/*/record.json'):
        row=READ(path)
        wire=READ(path.with_name('request.json'))
        u,t=row['unit']['root_id'],row['unit']['stage']
        if u not in pin['cards'] or sha(wire)!=row['request_sha256'] or row['reference_config_sha256']!=pin['service']:
            raise ValueError('Saved wire or service differs from its receipt')
        physical.append(row)
        if t=='OpenWriter':
            writers[u,sha(wire)]=str(path.relative_to(ROOT.parents[1]))
        else:
            key=(t,sha(wire))
            if key in grades:
                raise ValueError('Unanticipated duplicate physical grade')
            grades[key]=str(path.relative_to(ROOT.parents[1]))
    if Counter(sha(r) for r in physical)!=Counter(sha(r) for r in done['ledger']):
        raise ValueError('Ledger differs from physical receipts')
    rows={(r['uid'],r['method']):r for r in done['rows']}
    expected={(u,a) for u in pin['cards'] for a in (INC,SHORT,COMPACT)}
    expected.update((u,a) for u in pin['selected'] for a in (ORDINARY,TREAT))
    if set(rows)!=expected or len(rows)!=len(done['rows']):
        raise ValueError('Missing or duplicated an assigned output slot')
    for (u,a),r in rows.items():
        c=pin['cards'][u]
        if a==INC or not c['active']:
            if r!={**c['incumbent'],'method':a}:
                raise ValueError('Unchanged route or incumbent was not reused exactly')
            continue
        slot={ORDINARY:INC,TREAT:COMPACT}.get(a,a)
        w=c['wires'][slot]
        ref=c['refs'].get(a)
        if ref is None and a==COMPACT and u in pin['selected']:
            ref=c['refs'].get(TREAT)
        ref=ref or writers.get((u,sha(w)))
        if ref:
            bound=make_row(c,a,receipt(ref,w,pin['service']),w)
            for k in ('actor_status','actor_request_sha256','answer_sha256','answer','visible_ids'):
                if bound[k]!=r[k]:
                    raise ValueError('Delivered text, renderer, status or source exposure changed')
        elif r['actor_status']!='NO_WRITER_ASSIGNED':
            raise ValueError('Missing writer assignment recorded as a result')
    for row in done['ledger']:
        if row.get('automatic_retries',0):
            raise ValueError('Unexpected automatic retry')
    replay_grades(pin,rows,grades)
    return rows


def replay_grades(pin, rows, physical):
    fields=('scores','score','raw_scores','judge_statuses')
    references={t:{(u,a):r for u,a,r in READ(PRIVATE/(t+'_REFERENCES.json'))} for t in GRADES}
    consumed=set()
    class Stored:
        def stage(self,t,jobs,score):
            saved={}
            for k,w in jobs.items():
                arm=k[1].split('/')[0]
                name=references[t].get(k)
                if not name and (arm in (TREAT,ORDINARY) or pin['full_execution'] and arm==COMPACT):
                    address=t,sha(w)
                    name=physical[address]
                    consumed.add(address)
                saved[k]=receipt(name,w,pin['service']) if name else {
                    'status':'NO_NEW_GRADE_ASSIGNED','answer':None,'request_sha256':sha(w)}
            return saved
    check={}
    for (u,a),r in rows.items():
        if not pin['cards'][u]['active'] or a==INC:
            continue
        clean={field:value for field,value in r.items() if field not in fields}
        clean['score']=None
        check[u,a]=clean
    grade_jobs(list(check.values()),pin['cards'],Stored())
    if consumed!=set(physical):
        raise ValueError('Physical grading ledger has an unconsumed receipt')
    for (u,a),newrow in check.items():
        expected=rows[u,a]
        if a==COMPACT and u in pin['selected'] and a not in pin['cards'][u]['refs']:
            newrow=check[u,TREAT]
        for field in fields:
            if expected.get(field)!=newrow.get(field):
                raise ValueError('Cannot reproduce final recorded score for '+u+'/'+a+'/'+field)


class ArchivedGrades:
    def __init__(self,pin):
        self.pin=pin
    def stage(self,stage,jobs,score):
        refs=history(jobs,self.pin['service'],self.pin['cards'],HERE.name)
        return {k:receipt(refs[k],v,self.pin['service']) if k in refs else
                {'status':'NO_ARCHIVED_GRADE','answer':None,'request_sha256':sha(v)} for k,v in jobs.items()}


def section(cards,rows,domain,track,arms,main):
    cells,external,caps=cells_for(cards,rows,domain,track,arms)
    def pair(a,b):
        return metrics.compare(cards,cells,caps,a,b)
    observed=pair(*main)
    inherited_missing=sum(caps[c['uid']] for c in cards if not c['active'] and
                          cells.get((c['uid'],main[0])) is None and cells.get((c['uid'],main[1])) is None)
    low,high=observed['missing_bounds']
    return {'common':metrics.common(cards,cells,arms),
            'assigned_tasks':len(cards),'assigned_positions':sum(caps[c['uid']] for c in cards),
            'missing_bounds_with_known_identical_inherited_cells':[low+inherited_missing,high-inherited_missing],
            'per_method':{a:metrics.common(cards,cells,(a,)) for a in arms},
            'main_pair':observed,'group_robustness':paired_source_robustness(cards,cells,*main),
            'vs_references':{e:pair(main[0],e) for e in external}}


def auxiliary(pin,rows):
    out={}
    for name in (INC+'_'+SHORT,SHORT+'_'+COMPACT):
        a,b=name.split('_')
        cards=[c for c in pin['cards'].values() if name in c.get('aux',{})]
        extras={}
        for c in cards:
            for arm,path in zip((a,b),c['aux'][name],strict=True):
                w=c['wires'][arm]
                r=make_row(c,arm,receipt(path,w,pin['service']),w)
                extras[c['uid'],arm]=r
            extras[c['uid'],'G_COMMON']=rows[c['uid'],INC]
        grade_jobs(list(r for (_,tag),r in extras.items() if tag!='G_COMMON'),
                   pin['cards'],ArchivedGrades(pin))
        stages=Counter(Path(c['aux'][name][0]).parents[2].name for c in cards)
        measured={}
        for d,t in tracks():
            part=[c for c in cards if c['domain']==d]
            if part:
                measured[d+'/'+t]=section(part,extras,d,t,(a,b),(b,a))
        out[name]={'cases':len(cards),'actual_stage_counts':stages,'measured':measured}
    return out


def tracks():
    return [('RPEval','DetailedJudge'),('RPEval','Figure14Judge'),('BenchPreS','AAR'),('PersistBench','FR1')]


def main():
    p=READ(PRIVATE/'TRIAL_FROZEN.json')
    done=READ(PRIVATE/'SETTLED.json')
    rows=verify(p,done)
    for u in p['cards']:
        rows[u,'G_COMMON']=rows[u,INC]
    out={'registration':overview(p),'stages':done['dispatch'],
         'physical':len(done['ledger']),'request_status':Counter(r['status'] for r in done['ledger']),
         'reported_tokens':sum((r.get('usage') or {}).get('total_tokens',0) for r in done['ledger']),
         'unknown_token_counts':sum((r.get('usage') or {}).get('total_tokens') is None for r in done['ledger'])}
    for domain,track in tracks():
        cards=[c for c in p['cards'].values() if c['domain']==domain]
        sets={'all':cards,'active':[c for c in cards if c['active']],
              'unchanged':[c for c in cards if not c['active']]}
        for s in sorted({c['stratum'] for c in cards}):
            sets['all/'+s]=[c for c in cards if c['stratum']==s]
            sets['active/'+s]=[c for c in cards if c['active'] and c['stratum']==s]
        comparisons={}
        for key,subset in sets.items():
            if not subset: continue
            comparisons[key]=section(subset,rows,domain,track,(INC,SHORT,COMPACT),(COMPACT,INC))
        selected=[c for c in cards if c['uid'] in p['selected']]
        if selected:
            comparisons['contemporaneous']=section(selected,rows,domain,track,(ORDINARY,TREAT),(TREAT,ORDINARY))
            for s in sorted({c['stratum'] for c in selected}):
                comparisons['contemporaneous/'+s]=section([c for c in selected if c['stratum']==s],
                                    rows,domain,track,(ORDINARY,TREAT),(TREAT,ORDINARY))
        if domain=='PersistBench':
            comparisons['raw_rating_counts']={s:{a:dict(Counter(str((rows[c['uid'],a].get('score') or {}).get('rating'))
                    for c in cards if c['stratum']==s)) for a in (INC,SHORT,COMPACT)} for s in {c['stratum'] for c in cards}}
        out[domain+'/'+track]=comparisons
    aux_file=PRIVATE/'PRIOR_PAIRED_READOUT_V2.json'
    if aux_file.is_file():
        cache=READ(aux_file)
        if cache['freeze']!=sha(p):
            raise ValueError('Auxiliary readout is bound to a different experiment')
        out['historical_same_stage']=cache['result']
    else:
        out['historical_same_stage']=auxiliary(p,rows)
    (HERE/'RESULTS.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
    print(json.dumps({k:out[k] for k in ('physical','reported_tokens','request_status')}))


if __name__=='__main__':
    if sys.argv[1:]==['--archived-pairs']:
        p=READ(PRIVATE/'TRIAL_FROZEN.json')
        rows={(u,INC):c['incumbent'] for u,c in p['cards'].items()}
        from wide_development import ext
        ext.PROBE.freeze(PRIVATE/'PRIOR_PAIRED_READOUT_V2.json',{'freeze':sha(p),'result':auxiliary(p,rows)})
    elif not sys.argv[1:]:
        main()
    else:
        raise SystemExit('Usage: readout.sh [--archived-pairs]')
