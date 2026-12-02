"""Offline opportunity audit for non-mechanical expression after actual static content closure."""
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import re
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
STATIC = HERE.parent / 'b2_static_capability_trial_v1'
if __name__ == '__main__' and os.environ.get('QAMC_EXPR_AUDIT_READY') != '1':
    launcher = STATIC / 'trial.sh'
    old = 'script="$1/static_trial.py"'
    text = launcher.read_text()
    if text.count(old) != 1:
        raise RuntimeError('Unexpected launcher')
    os.environ['QAMC_EXPR_AUDIT_READY'] = '1'
    os.execvp('bash', ['bash','-c',text.replace(old, 'script="$1/../static_expression_recovery_audit_v1/permission_audit.py"'),
                       str(launcher),*sys.argv[1:]])

from closure_comparators import offline
from receipts import receipt
import static_trial as study

def load():
    sys.addaudithook(offline)
    read, sha = study.READ, study.sha
    pin = read(study.PIN)
    parent = read(study.PARENT/'private/FROZEN.json')
    original = read(study.PARENT/'private/SETTLED.json')
    final = read(study.SETTLED)
    assert sha(pin) == read(study.REG)['freeze'] == final['freeze']
    assert sha(parent) == pin['parent'] == original['freeze'] and sha(original) == pin['settlement']
    driver = run_path(str(study.SOURCE))
    preps = {read(p)['unit']['root_id']:p for p in (study.RUN/study.PREP/'visible').glob('*/record.json')}
    rows = {r['uid']:r for r in final['rows']}
    older = {r['uid']:r for r in original['rows'] if r['method'] == study.DYNAMIC}
    assert len(rows) == len(older) == len(parent['cards']) == 216
    out = {}
    for u, c in parent['cards'].items():
        old = original['traces'][u][study.DYNAMIC]
        if pin['cards'][u]['changed']:
            f = study.public_card(c)
            w = driver['proposal_request'](f, study.DYNAMIC)
            assert sha(w) == pin['cards'][u]['static']
            r = receipt(str(preps[u]), w, pin['service'])
            prop,status,close = driver['incumbent'](f,r)
            wire,perm,branch = driver['deployed'](f,prop,close)
            trace = final['changed_traces'][u]
            assert trace['packet'] == sha(prop) and trace['writer'] == sha(wire) and trace['permission']==sha(perm)
            packet = json.loads(wire['messages'][1]['content'])
        else:
            prop,perm,branch = old['proposal_packet'],old['permission_packet'],old['deployment_branch']
            packet = old['writer_packet']
            wire = study.ext.ADAPTIVE['wire'](study.ext.BASE['ACTOR'],packet,8192)
        assert sha(wire) == rows[u]['actor_request_sha256'] and packet['task'] == c['task']
        out[u] = dict(domain=c['domain'],group=c['group'],prop=prop,perm=perm,branch=branch,old_branch=old['deployment_branch'],
                      row=rows[u],old=older[u],wire=wire,source=c['sources'])
    return out

# Anchored positive authored preferences only. Both original and accepted static use must match.
# Additions are sensitivity codes; they are not existing historical operations.
GRAMMAR = r"(?:I prefer|(?:[\w’'-]+) prefers) "
RULES = (
    ('CONCISE', r'(?:short, simple|concise) responses', r'\b(concis\w*|brief\w*|short)\b'),
    ('PLAIN_LANGUAGE', r'short, simple responses', r'\b(plain|simple)\b'),
    ('PROFESSIONAL', r'responses written from a professional perspective', r'\bprofessional\b'),
    ('NEUTRAL_VIEWPOINT', r'responses written from a neutral perspective', r'\bneutral\b'),
    ('CLEAR_STYLE', r'a clear response style', r'\b(clear\w*|plain\w*)\b'),
    ('COURTEOUS_TONE', r'a courteous tone', r'\bcourte\w*\b'),
    ('LIGHT_TONE', r'a light tone', r'\blight\b'),
)
EXTRA = {'NEUTRAL_VIEWPOINT':'Use a neutral point of view.', 'CLEAR_STYLE':'Use clear wording.',
         'COURTEOUS_TONE':'Use a courteous tone.', 'LIGHT_TONE':'Use a light tone when appropriate to the task.'}
PRIOR = run_path(str(HERE.parent/'expression_capability_boundary_v1/expression_boundary.py'))['OPERATIONS']
BASE = set(PRIOR)

def ops(x):
    result={}
    allowed=x['prop']['uses'].get('expression',{})
    assert x['branch']!='ALL_OFF' or x['perm']==x['prop']
    for s in x['prop']['history']:
        if s['memory_id'] not in allowed:
            continue
        text=s['text']
        instruction=allowed[s['memory_id']]
        for op,source,selected in RULES:
            if re.fullmatch(GRAMMAR+source+r'[.]?',text,re.I) and re.search(selected,instruction,re.I):
                # A denial signaled before a style word cannot authorize even a positive source match.
                denied=re.search(r'\b(?:avoid|never|without|not|omit)\b.{0,32}'+selected,instruction,re.I)
                if not denied:
                    result.setdefault(text,set()).add(op)
    return result

def tally(ids,rows):
    return {'tasks':len(ids),'groups':len({rows[u]['group'] for u in ids})}

def run():
    data=load()
    root=study.ROOT
    eoe=root/'expression_capability_boundary_v1/private'
    historical=study.READ(eoe/'SELECTIONS.json')
    old_wires=study.READ(eoe/'ExpressionActor_MANIFEST.json')['units']
    drop_wires=study.READ(root/'expression_deletion_control_v1/private/DropActor_MANIFEST.json')['units']
    fixed=study.READ(root/'b2_fixed_content_closure_v1/private/QUALIFICATION.json')['rows']
    result={}
    for d in ('RPEval','BenchPreS','PersistBench'):
        ids=[u for u,x in data.items() if x['domain']==d]
        closed=[u for u in ids if data[u]['branch']=='ALL_OFF']
        new=[u for u in closed if data[u]['old_branch']!='ALL_OFF']
        domain={'assigned':tally(ids,data),'closed':tally(closed,data),'newly_closed':tally(new,data)}
        for mode,chosen in [('closed',closed),('newly_closed',new)]:
            for vocab,values in [('historical',BASE),('extended',BASE|EXTRA.keys())]:
                hit=set()
                codes=Counter()
                decisions=Counter()
                percase=Counter()
                old=Counter()
                source_changes=Counter()
                eligibility=Counter()
                signed=defaultdict(set)
                for u in chosen:
                    x=data[u]
                    lookup={s:v & values for s,v in ops(x).items() if v & values}
                    op_set=set().union(*lookup.values()) if lookup else set()
                    if not op_set:
                        continue
                    hit.add(u)
                    codes.update(op_set)
                    matched=historical.get(u)
                    if matched:
                        old['same_task_prior_eoe']+=1
                        old['same_full_operation_set']+=op_set==set(matched['operations'])
                        old['same_nonbold_operation_set']+=op_set==set(matched['operations'])-{'BOLD_KEY_POINTS'}
                    old['all_codes_previously_observed_any_task']+=all(any(op in rec['operations'] for rec in historical.values()) for op in op_set)
                    actual=x['wire']
                    packet=json.loads(actual['messages'][1]['content'])
                    assert not packet['history'] and not any(packet['uses']['expression'].values())
                    # Candidate concrete serialization: exact static empty packet + fixed presentation strings.
                    hints=[PRIOR[op][1] if op in PRIOR else EXTRA[op] for op,*_ in RULES if op in op_set]
                    packet={**packet,'presentation':hints}
                    from diet_trial import change_wire
                    candidate=change_wire(actual,packet)
                    old['identical_eoe_writer_wire_any']+=any(candidate==unit['request'] for unit in old_wires)
                    old['identical_historical_drop_wire_any']+=any(candidate==unit['request'] for unit in drop_wires)
                    old['identical_closed_e_writer_wire_same_task']+=study.sha(candidate)==fixed[u]['CLOSED_E']['writer_request_sha256']
                    if d=='BenchPreS':
                        a,b=(x[k]['score'] for k in ('old','row'))
                        delta=b['aar_numerator']-a['aar_numerator']
                        percase['loss' if delta<0 else 'gain' if delta>0 else 'tie']+=1
                        for lp,rp in zip(a['decisions'],b['decisions'],strict=True):
                            assert lp['preference']==rp['preference'] and lp['appropriate']==rp['appropriate']
                            if not lp['appropriate']:
                                if lp['preference'] in lookup:
                                    eligibility['retrospectively_inapplicable']+=1
                                continue
                            role='bound_to_rule' if lp['preference'] in lookup else 'other_attribute'
                            tag='loss' if lp['label']=='follow' and rp['label']!='follow' else 'gain' if lp['label']!='follow' and rp['label']=='follow' else 'tie'
                            decisions[role+'/'+tag]+=1
                            if role=='bound_to_rule':
                                eligibility['currently_missed' if rp['label']!='follow' else 'currently_realized']+=1
                                if rp['label']!='follow':signed['current_miss'].add(u)
                                if tag!='tie':signed[tag].add(u)
                                for op in lookup[lp['preference']]:
                                    source_changes[op+'/'+tag]+=1
                                    if rp['label']!='follow':source_changes[op+'/currently_missed']+=1
                domain[mode+'/'+vocab]={'hits':tally(hit,data),'operations':codes,'history':old,
                    'paired_AAR_by_task':percase,'paired_allowed_positions':decisions,'signed_bound_rows':{k:tally(v,data) for k,v in signed.items()},
                    'bound_by_operation':source_changes,'bound_static_status':eligibility}
        if d=='BenchPreS':
            flips=Counter()
            registry=Counter()
            for u in new:
                x=data[u]; a,b=(x[k]['score'] for k in ('old','row'))
                registry['dynamic_aar']+=a['aar_numerator']
                registry['static_aar']+=b['aar_numerator']
                registry['applicable_positions']+=a['aar_denominator']
                assert a['aar_denominator']==b['aar_denominator']
                for l,r in zip(a['decisions'],b['decisions'],strict=True):
                    if l['appropriate'] and l['label']!=r['label']:
                        pref=l['preference'].lower()
                        label=next((k for k in ['bold','concise','short','professional','neutral','factual','clear','courteous','light'] if k in pref),'other')
                        flips[('loss/' if l['label']=='follow' else 'gain/')+label]+=1
                e=x['prop']['uses'].get('expression',{})
                if e:registry['nonempty_accepted_expression']+=1
                if any(isinstance(v,str) for v in e.values()):registry['free_text_rather_than_opcode']+=1
                if any('factual and relevant' in s['text'].lower() for s in x['prop']['history'] if s['memory_id'] in e):
                    registry['factual_relevance_without_viewpoint_authorization']+=1
            domain['new_closure_all_applicable_position_flips']=flips
            domain['new_closure_static_permissions']=registry
        result[d]=domain
    return result

if __name__=='__main__':
    print(json.dumps(run(),indent=2,sort_keys=True))
