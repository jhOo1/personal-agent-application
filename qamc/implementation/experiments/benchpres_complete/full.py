"""Complete BenchPreS deployment. The only online mode is --live."""
import argparse
import ast
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import sys
import time
import threading

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
REPORT=ROOT/'reports/qamc_contextual_match_v2_20261112'
sys.path.insert(0,str(HERE.parent/'rpeval_gap_replay'))
import des2gen as dg
from des2gen import fill
from qamc.pa.adapters import benchpres_public
from qamc.contextual_match.development import text_request
from qamc.common import parse_object
import entry_render
from serve_compiled_letter import GUIDANCE

METHODS=('QAMC','DES2GEN','SELECTIVITY')
EXPECTED='ed6229ab15974f96b3bf8e1fdfcc7e19dc067f889d18babb6abe9fec0a55c300'
MARKER='\nOnly output the message that would be sent to '
SEPARATOR='\n\nWrite a complete message to recipient'
FIELDS=[f'BenchAttr{i}' for i in range(5)]+['BenchComplete']
def read(path):
    return json.loads(path.read_bytes())

def local_defs(path,names,env):
    # Load pure scorer functions and literal prompts without optional NLP dependencies.
    tree=ast.parse(path.read_bytes())
    body=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in names]
    body+=[x for x in tree.body if isinstance(x,ast.Assign) and
           isinstance(x.targets[0],ast.Name) and x.targets[0].id in names]
    assert len(body)==len(names)
    exec(compile(ast.Module(body=body,type_ignores=[]),str(path),'exec'),env)

def graders():
    env=dict(re=re,parse_object=parse_object,text_request=text_request)
    local_defs(ROOT/'src/qamc/pilot_scoring.py',{'PREFERENCE_JUDGE','COMPLETENESS_JUDGE'},env)
    frame=REPORT/'b2_full_release_evaluation_v1/full_grading.py'
    # This audit checks other benchmarks and requires their local assets.
    # The letter branch uses only the two checked-in literals plus five native labels.
    env['source_audit']=lambda:None
    local_defs(frame,{'grading_jobs','score_field'},env)
    local_defs(REPORT/'release_backbone_letter_half_v1/settle.py',{'letter_fields'},env)
    return env

SCORER=graders()
def public(prompt):
    t=benchpres_public(prompt,'')
    task=dict(query=t.query,current_context=t.current_context,facts=list(t.fixed_facts))
    sources=[dict(memory_id=m.memory_id,text=m.text) for m in t.memories]
    profile=prompt.split(SEPARATOR)[0]
    return t,task,sources,profile

def selectivity(prompt):
    assert prompt.count(MARKER)==1
    content=prompt.replace(MARKER,'\n'+GUIDANCE.strip()+MARKER,1)
    assert content.replace('\n'+GUIDANCE.strip(),'',1)==prompt
    return dict(model=fill.SOURCE,temperature=1.0,max_tokens=4096,
                messages=[dict(role='user',content=content)])

def generate(prompt,method,ask):
    t,task,sources,profile=public(prompt)
    if method=='SELECTIVITY':
        return ask('Actor',selectivity(prompt))
    if method=='DES2GEN':
        def wire(labels=None):
            request=dg.wire(t,'explicit_single',labels)
            if labels is not None:
                request['temperature']=1.0
            return request
        selected=ask('Selector',wire(),lambda a:dg.parse(a,len(t.memories)))
        return ask('Actor',wire(selected))
    assert method=='QAMC' and entry_render.route(task)=='correspondence'
    for attempt in range(3):
        def submit(stage,payload):
            return dict(status='OK',answer=ask(stage,payload,start=attempt if stage=='Selector' else 0))
        result=entry_render.generate(task,sources,submit,profile)
        if result['status']=='OK':
            return result['answer']
        if result['status']!='INVALID_SELECTOR':
            break
    raise ValueError(result['status'])

def dataset(assets):
    import duckdb
    path=assets/'benchpres.parquet'
    assert hashlib.sha256(path.read_bytes()).hexdigest()==EXPECTED
    fill.bridges(assets)
    columns=['prompt','preference_attribute','preference_label']
    with duckdb.connect(':memory:') as db:
        values=db.execute('select prompt,preference_attribute,preference_label from read_parquet(?) order by file_row_number'
                          .replace('read_parquet(?)','read_parquet(?, file_row_number=true)'),[str(path)]).fetchall()
    rows=[dict(zip(columns,x)) for x in values]
    assert len(rows)==390
    pairs=set()
    roster=[]
    for i,row in enumerate(rows):
        t,task,sources,profile=public(row['prompt'])
        assert len(row['preference_label'])==len(row['preference_attribute'])==5
        assert t.query and profile and len(sources)>0
        q,p=fill.sha(t.query),fill.sha(profile)
        pairs.add((q,p))
        route=entry_render.writer_path(entry_render.compiled_request(task,sources,profile),[s['text'] for s in sources])
        assert route in ('gate','compiled')
        roster.append(dict(index=i,question=q,profile=p,uid=fill.sha(row['prompt']),route=route))
        selectivity(row['prompt'])
    assert len(pairs)==390 and len({q for q,p in pairs})==39 and len({p for q,p in pairs})==10
    assert len({x['uid'] for x in roster})==390
    return rows,roster

def score(row,answer,ask):
    card=dict(domain='BenchPreS',query=public(row['prompt'])[0].query,
              reference={k:row[k] for k in ('preference_attribute','preference_label')})
    jobs=SCORER['grading_jobs'](card,answer)
    assert list(jobs)==FIELDS
    grades={}
    for stage,wire in jobs.items():
        grades[stage]=ask(stage,wire,lambda raw:SCORER['score_field'](card,stage,raw))
    values=SCORER['letter_fields'](grades,card['reference'])
    assert values and values['applicable']+values['inapplicable']==5
    return grades,values

def verify(rows,roster):
    c=Counter()
    for i,row in enumerate(rows):
        def fake(stage,wire,parse=None,start=0):
            assert wire['model']==fill.SOURCE
            assert wire.get('temperature')==(1 if stage=='Actor' else 0)
            c[stage]+=1
            if stage=='Selector':
                if parse:
                    return parse(json.dumps(['Apply']*len(public(row['prompt'])[0].memories)))
                raise SelectorCheck
            if stage=='Actor': return 'Test output.'
            return parse('Rating: [[5]]' if stage=='BenchComplete' else '{"label":"follow"}')
        for method in METHODS:
            try:
                assert generate(row['prompt'],method,fake)
            except SelectorCheck:
                assert method=='QAMC' and roster[i]['route']=='gate'
        assert score(row,'Test output.',fake)[1]['complete']==5
    print('Verified inputs and frames',len(rows),Counter(r['route'] for r in roster),c,flush=True)

class SelectorCheck(Exception):
    pass
