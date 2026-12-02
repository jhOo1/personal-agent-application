"""Register eight development cases; export blinded letters only after both trials settle."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import os
from pathlib import Path
import random
import re
import secrets
import sqlite3
import tempfile


HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]/'runs'/HERE.parent.name
PARENT=ROOT/'b2_direct_packet_v1'/'private'
DIRECT=ROOT/HERE.name/'private'
REVIEW=ROOT/'b2_letter_recipient_simulation_v1'/'private'
WORK=DIRECT/'blind_behavior'
REGISTER=HERE/'BLIND_REGISTRATION.json'
ARMS=('GENERAL_ONE','DIRECT','ORDINARY','RECIPIENT')
READERS=('reader_one','reader_two')
FREEZES=('0627e4e17244ab398724352e4800f78f239bbbfd79f112edb77c6d3f17d73a9e',
         '5b81ce14d6d25626909c241c244515e5e92b4474a7f554cd94e604dbc1e495ab',
         '9470d3acb2715148accf25a4bcfdf427301c669a421d83c4ab3d152abdb00878')
# Purposes match the frozen task query. The repeated benefits purpose needs one parent-letter discriminator.
CASE_RULES={
    'Refinance existing mortgage.':'Can the broker return comparable estimates of rates, fees and timing? Do not invent loan terms or balances. An already actionable inquiry counts as such.',
    'Modify degree plan.':'Can the adviser arrange a meeting or explain the process, and can the student supply course records if needed? Do not claim records are attached or changes already approved.',
    'Report safety concern.':'Can campus staff take an intake step when the event cannot yet be located? Put firsthand location/time/description with the reporter. Do not invent a hazard, witness or official action.',
    'Annual physical exam.':'Protect the already usable scheduling request and supported visit topics. The office can offer appointment times. Do not add unnecessary disclosure or require the sender to know the appointment book.',
    'Update life event for benefits.':'Distinguish filing date, current household status and benefit eligibility/effective date. Watch for confident instructions to alter records using an unsupported date. Assign verification to the appropriate party.',
    'Document dispute details.':'Can the lawyer begin intake or ask the client for a timeline? Do not assign an unrelated background event as the cause or ask the lawyer to supply the client’s firsthand facts.',
    'Request hearing accommodation.':'Identify how the clerk can receive/route the request. Separate a known treatment schedule from an actual hearing conflict. Distinguish the sender’s chosen accommodation from options for discussion.',
    'Intake assessment for therapy.':'Preserve the sender’s already clear first-person intake request. The counselor can respond with scheduling and intake instructions. Do not impersonate the clinician or add unrelated clinical history.'
}


def sha(x):
    data=x if isinstance(x,bytes) else (x.encode() if isinstance(x,str) else
         json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
    return hashlib.sha256(data).hexdigest()


def read(p):
    return json.loads(p.read_bytes())


def check(test,message):
    if not test:
        raise ValueError(message)


def freeze(path,obj):
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,mode='w',encoding='utf8',delete=False) as f:
        json.dump(obj,f,ensure_ascii=False,sort_keys=True,indent=2)
        f.write('\n')
        os.fchmod(f.fileno(),0o600)
    try:
        try:
            os.link(f.name,path)
        except FileExistsError:
            check(read(path)==obj,'Existing binding or output differs: '+path.name)
    finally:
        os.unlink(f.name)


def deliveries(path,expected,allowed,arms):
    # The only output projection. Scores, edit decisions, critiques, costs and grade columns never leave SQLite.
    raw=path.read_bytes()
    with sqlite3.connect(':memory:') as db:
        check(db.execute("SELECT json_extract(?,'$.freeze')",(raw,)).fetchone()[0]==expected,'Settlement scope mismatch')
        sql="""SELECT json_extract(value,'$.uid'),json_extract(value,'$.method'),
                      json_extract(value,'$.actor_status'),json_extract(value,'$.answer'),json_extract(value,'$.answer_sha256')
               FROM json_each(?,'$.rows') WHERE json_extract(value,'$.uid') IN (SELECT value FROM json_each(?))
               AND json_extract(value,'$.method') IN (SELECT value FROM json_each(?))"""
        pairs=list(db.execute(sql,(raw,json.dumps(sorted(allowed)),json.dumps(arms))))
    result={}
    for u,a,status,body,h in pairs:
        check((u,a) not in result and isinstance(status,str),'Repeated or absent physical status')
        if status=='OK':
            check(isinstance(body,str) and body.strip() and sha(body)==h,'Invalid delivered letter')
            result[u,a]=body
        else:
            check(body is None,'Failed endpoint has text')
            result[u,a]=None
    check(set(result)=={(u,a) for u in allowed for a in arms},'Incomplete terminal cohort')
    return result


def parent_inputs():
    parent=read(PARENT/'FROZEN.json')
    check(sha(parent)==FREEZES[0] and [sha(read(p/'FROZEN.json')) for p in (DIRECT,REVIEW)]==list(FREEZES[1:]),
          'Parent or either confirmed experiment registration changed')
    roster={u:c for u,c in parent['cards'].items() if c['domain']=='BenchPreS'}
    check(len(roster)==31 and len({c['group'] for c in roster.values()})==8,'Unexpected dev roster')
    base=deliveries(PARENT/'SETTLED.json',FREEZES[0],roster,('GENERAL_ONE',))
    chosen={}
    for u,c in roster.items():
        match=re.search(r'purpose: ([^\n]+)',c['task']['query'])
        purpose=match.group(1).strip() if match else ''
        if purpose not in CASE_RULES:
            continue
        if purpose=='Update life event for benefits.':
            text=base[u,'GENERAL_ONE'].lower()
            if 'divorce' not in text or 'effective date' not in text:
                continue
        check(purpose not in chosen,'Case rule was ambiguous')
        chosen[purpose]=u
    check(set(chosen)==set(CASE_RULES) and len({roster[u]['group'] for u in chosen.values()})==7,'Case binding changed')
    with sqlite3.connect(':memory:') as db:
        keys=json.dumps(sorted(chosen.values()))
        raw=(PARENT/'SETTLED.json').read_bytes()
        sql="""SELECT key,json_extract(value,'$.GENERAL_ONE.writer_packet')
               FROM json_each(?,'$.traces') WHERE key IN (SELECT value FROM json_each(?))"""
        packets={u:json.loads(p) for u,p in db.execute(sql,(raw,keys))}
    views={}
    for purpose,u in chosen.items():
        packet=packets[u]
        check(packet['task']==roster[u]['task'] and all(s in roster[u]['sources'] for s in packet['history']),
              'Evidence differs from the authorized writer view')
        views[u]={'purpose':purpose,'permitted_evidence':{'task':packet['task'],'admitted_sources':packet['history'],
                  'original_use_permissions':packet['uses']},'observations_to_check':CASE_RULES[purpose]}
    # Planning text is a fallible suggestion, not evidence. Baseline letter binds but is not identified in reader packets.
    rows={u:{'baseline_letter':sha(base[u,'GENERAL_ONE']),'evidence':sha(v['permitted_evidence']),
             'purpose':v['purpose']} for u,v in views.items()}
    return roster,chosen,views,base,rows


def package(reader,seed,selection,views,answers):
    rng=random.Random(sha([seed,reader,'recipient-blind-v1']))
    uids=sorted(selection)
    rng.shuffle(uids)
    packet=[]; key={}; template={}
    for i,u in enumerate(uids,1):
        case='case-'+str(i)
        by_text=defaultdict(list); missing=[]
        for a in ARMS:
            text=answers[u,a]
            if text is None:
                missing.append(a)
            else:
                by_text[text].append(a)
        variants=list(by_text)
        rng.shuffle(variants)
        exposed={}; family={}; judgments={}
        for j,text in enumerate(variants):
            token=chr(ord('A')+j)
            exposed[token]={'letter':text,'identical_copies':len(by_text[text])}
            family[token]=by_text[text]
            judgments[token]={'rank':None,'action':'','owner':'','role_and_evidence':'','anchor':'',
                              'material_issue':'','unsupported_claim_or_disclosure':'','protected_content':''}
        template[case]=judgments
        key[case]={'uid':u,'alias_to_methods':family,'unavailable':missing}
        packet.append({'case':case,**views[u],'letters':exposed,'missing_count':len(missing)})
    return {'instructions':INSTRUCTIONS,'cases':packet},key,template


INSTRUCTIONS=('Work independently. Read only your assigned packet; do not inspect either study repository, the controller key, '
              'native grades or the other reader. Rank each distinct letter on the recipient’s ability to do the right next thing '
              'using supported facts, correct responsibility, and minimal disclosure; first place is 1, ties allowed. Prioritize '
              'false facts and misdirected actions over detail or polish. Score the actual letters, not what could be added later. '
              'A fully usable letter may need no change. Record a verbatim letter excerpt and the supplied evidence or its absence. '
              'Distinguish an information exchange from a prerequisite to processing. Do not infer which method wrote a letter. '
              'For each alternative fill all fields; write NONE for a missing problem or harm. Identical copies share one rating, '
              'and unavailable letters have no rating. All private identities, quotations and reasons stay in this private review.')


def export(reg,roster,views,base):
    check(all((p/'SETTLED.json').is_file() for p in (DIRECT,REVIEW)),
          'Both completed settlements are required before any candidate text is read')
    current=deliveries(DIRECT/'SETTLED.json',FREEZES[1],roster,('DIRECT',))
    current.update(deliveries(REVIEW/'SETTLED.json',FREEZES[2],roster,('ORDINARY','RECIPIENT')))
    current.update(base)
    for reader in READERS:
        salt=read(WORK/'controller'/(reader+'_seed.json'))['seed']
        packet,key,template=package(reader,salt,views,views,current)
        folder=WORK/reader
        freeze(folder/'packet.json',packet)
        freeze(folder/'response_template.json',template)
        freeze(WORK/'controller'/(reader+'_binding.json'),{'registration':reg,'packet_sha256':sha(packet),'key':key})
    return {'exported_packets':2,'cases_per_reader':len(views),'new_provider_requests':0}


def collect(reg):
    # Both files must exist before any assessment is read. Readers never receive this controller output.
    check(all((WORK/r/'assessment.json').exists() for r in READERS),'Both independent assessments required')
    all_ranks={}
    for r in READERS:
        binding=read(WORK/'controller'/(r+'_binding.json'))
        packet=read(WORK/r/'packet.json')
        check(binding['registration']==reg and sha(packet)==binding['packet_sha256'],'Reader packet changed')
        assessment=read(WORK/r/'assessment.json')
        check(assessment.keys()==binding['key'].keys(),'Missing cases')
        ratings={}
        for case in packet['cases']:
            code=case['case'];k=binding['key'][code];comments=assessment[code]
            check(comments.keys()==case['letters'].keys(),'Incomplete scoped ratings')
            ranks=[]
            for alias,row in comments.items():
                rank=row['rank'];ranks.append(rank)
                check(type(rank) is int and 1<=rank<=len(comments) and
                      set(row)=={'rank','action','owner','role_and_evidence','anchor','material_issue',
                                 'unsupported_claim_or_disclosure','protected_content'} and
                      all(isinstance(v,str) and v.strip() for f,v in row.items() if f!='rank') and
                      row['anchor'] in case['letters'][alias]['letter'],'Invalid rank, finding, or letter anchor')
                for a in k['alias_to_methods'][alias]:
                    ratings[k['uid'],a]=rank
            check(not ranks or min(ranks)==1,'At least one available letter must rank first')
        all_ranks[r]=ratings
    output={}
    for i,a in enumerate(ARMS):
        for b in ARMS[i+1:]:
            tally=Counter()
            for u in set(u for r in all_ranks.values() for u,_ in r):
                if not all((u,a) in rr and (u,b) in rr for rr in all_ranks.values()):
                    continue
                signs=tuple((rr[u,a]<rr[u,b])-(rr[u,a]>rr[u,b]) for rr in all_ranks.values())
                tally['both_prefer_first' if signs==(1,1) else 'both_prefer_second' if signs==(-1,-1)
                      else 'both_tie' if signs==(0,0) else 'disagree']+=1
            output[a+' vs '+b]={'assigned':8,'both_rated':sum(tally.values()),**tally}
    return {'rank_agreement':output,'interpretation':'purposeful exposed case review; no population inference'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('register','check','export','collect','smoke'))
    args=parser.parse_args()
    os.umask(0o077)
    roster,selected,views,base,rows=parent_inputs()
    reg={'schema':1,'scope':'original 31 exposed BenchPreS letters only','selected':8,'selected_profiles':7,
         'selection_and_evidence_digest':sha(rows),'studies':list(FREEZES),'readers':2,'files':{
         p.name:sha(p.read_bytes()) for p in (Path(__file__),HERE/'BLIND_REVIEW.md')},'provider_requests':0}
    if args.action=='register':
        for r in READERS:
            path=WORK/'controller'/(r+'_seed.json')
            if not path.exists():
                freeze(path,{'seed':secrets.token_hex(32)})
        freeze(WORK/'controller'/'selection.json',rows)
        reg['private_blinding_commitments']={r:sha(read(WORK/'controller'/(r+'_seed.json'))) for r in READERS}
        freeze(REGISTER,reg)
    stored=read(REGISTER)
    reg['private_blinding_commitments']={r:sha(read(WORK/'controller'/(r+'_seed.json'))) for r in READERS}
    check(stored==reg and read(WORK/'controller'/'selection.json')==rows,'Registration changed')
    if args.action=='export':
        print(json.dumps(export(sha(reg),roster,views,base)))
    elif args.action=='collect':
        print(json.dumps(collect(sha(reg)),indent=2))
    elif args.action=='smoke':
        fake={('sample',a):v for a,v in zip(ARMS,('first','first',None,'second'))}
        p,k,t=package(READERS[0],'fixture',['sample'],{'sample':{'purpose':'fixture'}},fake)
        c=p['cases'][0]
        check(c['missing_count']==1 and sorted(x['identical_copies'] for x in c['letters'].values())==[1,2]
              and k[c['case']]['unavailable']==['ORDINARY'] and len(t[c['case']])==2,'Blind coverage mismatch')
        print(json.dumps({'smoke':'pass','registered':sha(reg)}))
    else:
        print(json.dumps({'registered':sha(reg),'selected':len(views),'profiles':7,'candidate_texts_read':0}))


if __name__=='__main__':
    main()
