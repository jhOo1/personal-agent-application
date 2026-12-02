"""Check exact first-pass, writer and scorer reuse for a genuinely static B2 router."""
import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
from runpy import run_path
import sqlite3
import sys
import tempfile

from closure_comparators import offline
from packet_outcomes import native
from receipts import receipt
from specialist_contracts import LANES
from wide_development import READ, ROOT, sha


HERE = Path(__file__).resolve().parent
BASE = ROOT/'b2_direct_packet_v1'
EARLY = ROOT/'adaptive_capability_composition_v1'
TRACKS = {'RPEval':('DetailedJudge','Figure14Judge'), 'BenchPreS':('AAR',), 'PersistBench':('FR1',)}
FIELD_COUNT = {'RPEval':2,'BenchPreS':6,'PersistBench':1}
BLOCK = ('seal','holdout','heldout','held_out','held-out','confirm','phase_check','phase-check','reserv','shadow',
         'b2_static_capability_trial_v1','b2_static_capability_control_v1')
REGISTRATION = '0627e4e17244ab398724352e4800f78f239bbbfd79f112edb77c6d3f17d73a9e'


def check(value, message):
    if not value:
        raise ValueError(message)


def inventory(wires, service):
    """Read index schemas; return only registered UID + full wire SHA matches from exposed storage."""
    repo = ROOT.parents[1]
    requests = {sha(w):w for w in wires.values()}
    ids = json.dumps(sorted(wires))
    digests = json.dumps(sorted(requests))
    hits, envelopes, scan = defaultdict(list), defaultdict(list), Counter()
    sql = """SELECT unit_key,request_sha,json_extract(unit_json,'$.root_id') FROM samples
             WHERE request_sha IN (SELECT value FROM json_each(?))
             AND json_extract(unit_json,'$.root_id') IN (SELECT value FROM json_each(?))"""
    for parent in (repo/'runs', repo/'reports'):
        for directory, children, files in os.walk(parent):
            children[:] = sorted(n for n in children if n not in ('visible','.git','__pycache__') and
                                 not any(part in n.lower() for part in BLOCK))
            folder = Path(directory)
            if 'samples.sqlite' in files:
                path=folder/'samples.sqlite'
                with sqlite3.connect(path.as_uri()+'?mode=ro',uri=True) as db:
                    if {'unit_json','request_sha','unit_key'} <= {r[1] for r in db.execute('PRAGMA table_info(samples)')}:
                        scan['compatible_sample_indexes'] += 1
                        for key,digest,uid in db.execute(sql,(digests,ids)):
                            physical=folder/'visible'/key/'record.json'
                            if not physical.is_file():
                                continue
                            rec=READ(physical)
                            check(rec['unit']['root_id']==uid and rec['request_sha256']==digest,'Index/receipt identity changed')
                            if rec['reference_config_sha256']!=service:
                                continue
                            check(READ(physical.with_name('request.json'))==requests[digest],
                                  'Exact request hash hit did not preserve wire')
                            hits[digest].append((uid,physical))
            if folder.name!='private':
                continue
            for name in sorted(f for f in files if f.endswith('_ARCHIVE.json') and
                               ('General' in f or 'Propose' in f or 'PacketPreparation' in f)):
                # Packed original first-pass response envelopes, with no score-bearing fields.
                blob=(folder/name).read_bytes()
                with sqlite3.connect(':memory:') as db:
                    filtered = db.execute("""SELECT json_extract(value,'$[0]'),json_extract(value,'$[2].request_sha256')
                        FROM json_each(?) WHERE type='array' AND json_extract(value,'$[0]') IN
                        (SELECT value FROM json_each(?)) AND json_extract(value,'$[2].request_sha256') IN
                        (SELECT value FROM json_each(?))""",(blob,ids,digests))
                    for uid,digest in filtered:
                        envelopes[digest].append((uid,str((folder/name).relative_to(repo))))
                scan['packed_generalist_or_proposer_archives'] += 1
    return hits,envelopes,scan


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export-private',action='store_true')
    args=parser.parse_args()
    sys.addaudithook(offline)
    driver=run_path(str(HERE.parent/BASE.name/'trial.py'))
    pin=READ(BASE/'private/FROZEN.json')
    check(sha(pin)==REGISTRATION==READ(HERE.parent/BASE.name/'REGISTRATION.json')['freeze'],'Changed direct trial')
    checked_files=pin['source_files']
    for name,digest in checked_files.items():
        check(sha((HERE.parent/name).read_bytes())==digest,'Registered dependency changed: '+name)
    cards=pin['cards']
    check(Counter(c['domain'] for c in cards.values())=={'RPEval':151,'BenchPreS':31,'PersistBench':34},'Wrong roster')
    check(tuple(LANES)==('influence','grounding','expression'),'Unexpected canonical lane order')
    wires, same = {}, {}
    for uid,card in cards.items():
        control=driver['proposal_request'](card,'GENERAL_ONE')
        static=driver['proposal_request']({**card,'active':LANES},'GENERAL_ONE')
        check(sha(control)==card['prep_hashes']['GENERAL_ONE'] and control['model']==static['model']==pin['model'],
              'Preparation does not reproduce the registered baseline')
        original_payload, fixed_payload = [json.loads(w['messages'][1]['content']) for w in (control,static)]
        check(fixed_payload['active']==list(LANES) and fixed_payload['total_passes']==3 and fixed_payload['pass']==1 and
              {k:v for k,v in original_payload.items() if k not in ('active','total_passes')}==
              {k:v for k,v in fixed_payload.items() if k not in ('active','total_passes')} and
              {k:v for k,v in control.items() if k!='messages'}=={k:v for k,v in static.items() if k!='messages'}
              and control['messages'][0]==static['messages'][0], 'More than activation changed')
        same[uid]=static==control
        check(same[uid]==(tuple(card['active'])==LANES),'Unexpected same-wire condition')
        wires[uid]=static
    # Fix all online identities before consulting historical outputs or score-bearing rows.
    binding=sha([[u,sha(wires[u]),sha(cards[u]['task']),sha(cards[u]['sources']),sha(cards[u]['plan'])]
                 for u in sorted(wires)])
    hits,packed,scan=inventory(wires,pin['service'])
    settled=READ(BASE/'private/SETTLED.json')
    check(settled['freeze']==REGISTRATION,'Settlement mismatch')
    rows={r['uid']:r for r in settled['rows'] if r['method']=='GENERAL_ONE'}
    check(rows.keys()==wires.keys(),'Missing General-One target')
    prep_paths={}
    for path in (BASE/'PacketPreparation/visible').glob('*/record.json'):
        unit=READ(path)['unit']
        if unit['method']=='GENERAL_ONE':
            prep_paths[unit['root_id']]=path
    writer_paths={}
    for path in (BASE/'PacketWriter/visible').glob('*/record.json'):
        unit=READ(path)['unit']
        writer_paths[unit['root_id'],unit['method']]=path
    writer_origins={(u,a):(du,da,digest) for u,a,du,da,digest in settled['physical_origins']['PacketWriter']}
    counts, pathgroups, groups=defaultdict(Counter),defaultdict(Counter),defaultdict(set)
    histories=Counter()
    writer_functions=Counter()
    donors={}
    missing_by_domain=defaultdict(set)
    known_writers=set()
    for uid,c in cards.items():
        digest=sha(wires[uid])
        possible=hits.get(digest,[])
        evidence=packed.get(digest,[])
        # Prefer the contemporaneous General-One draw for identity cases. Dedup only complete wires.
        matching=sorted(possible,key=lambda r:(r[1]!=prep_paths.get(uid),r[0]!=uid,str(r[1])))
        old_control=c['controls_origin'].split('/')[2]
        current=counts[c['domain']]
        current['tasks']+=1
        key='static_already_active' if same[uid] else 'static_changes_preparation'
        current[key]+=1
        pathgroups[old_control][key]+=1
        groups[c['domain'],key].add(c['group'])
        if same[uid]:
            check(matching and matching[0][1]==prep_paths[uid], 'Missing registered identical preparation')
        donors[uid]={'static_wire_sha256':digest,'same_preparation_as_general_one':same[uid],
                     'physical_path':None, 'physical_uid':None,'status':None}
        if matching:
            donor_uid,path=matching[0]
            reply=receipt(str(path),wires[uid],pin['service'])
            donors[uid].update(physical_path=str(path.relative_to(ROOT.parents[1])),physical_uid=donor_uid,
                               status=reply['status'])
            for run_name in {p.relative_to(ROOT.parents[1]).parts[2] for _,p in possible}:
                histories[run_name]+=1
            current['exact_physical_preparation']+=1
            current['prep_success']+=reply['status']=='OK'
            current['exact_packed_envelope_also_present']+=bool(evidence)
            card={**c,'active':LANES}
            packet,statuses,close=driver['incumbent'](card,reply)
            writer,permissions,branch=driver['deployed'](card,packet,close)
            trace=settled['traces'][uid]['GENERAL_ONE']
            if same[uid]:
                check(packet==trace['proposal_packet'] and statuses==trace['prep_statuses'] and
                      sha(writer)==rows[uid]['actor_request_sha256'] and permissions==trace['permission_packet'],
                      'Same preparation does not reproduce physical writer and delivery permissions')
                du,da,writer_digest=writer_origins[uid,'GENERAL_ONE']
                check(writer_digest==sha(writer) and du in cards,'Writer logical assignment differs')
                response=receipt(str(writer_paths[du,da]),writer,pin['service'])
                check(response['status']==rows[uid]['actor_status'] and response['answer']==rows[uid]['raw_answer'],
                      'Writer physical status/raw answer differs')
                current['same_writer_and_render_permissions']+=1
                current['successful_original_writer']+=rows[uid]['actor_status']=='OK'
                current['parsed_all_three_proposals']+=all(statuses.get(l)=='OK' for l in LANES)
                writer_functions[branch]+=1
                known_writers.add(sha(writer))
                if rows[uid]['actor_status']=='OK':
                    final=driver['guarded_delivery'](rows[uid]['raw_answer'],permissions,c['sources'])
                    check(final==rows[uid]['answer'] and sha(final)==rows[uid]['answer_sha256'],'Rendered output changed')
                for t in TRACKS[c['domain']]:
                    current[t+'/score_available'] += native(c,rows[uid],t) is not None
            else:
                raise ValueError('Additional full preparation found; bind its real downstream writer and grades')
        else:
            check(not evidence, 'Packed-only exact preparation requires source binding before counting as missing')
            current['missing_exact_preparation']+=1
            missing_by_domain[c['domain']].add(digest)
            current['new_writer_lower_bound']+=0
            current['new_writer_upper_bound']+=1
            current['new_grade_lower_bound']+=0
            current['new_grade_upper_bound']+=FIELD_COUNT[c['domain']]
    for (domain,key),values in groups.items():
        counts[domain][key+'_source_groups']=len(values)
    miss=[sha(wires[u]) for u in wires if not hits.get(sha(wires[u]))]
    for domain,digests in missing_by_domain.items():
        counts[domain]['distinct_missing_preparation_wires']=len(digests)
    donor_map={'schema':1,'parent_freeze':REGISTRATION,'service':pin['service'],'model':pin['model'],
               'static_request_and_control_inputs_freeze':binding,'rows':donors}
    if args.export_private:
        folder=ROOT/HERE.name/'private'
        folder.mkdir(mode=0o700,parents=True,exist_ok=True)
        ignore=folder/'.gitignore'
        if not ignore.exists():
            ignore.write_text('*\n',encoding='utf8')
        target=folder/'PREPARATION_DONORS.json'
        if target.exists():
            check(READ(target)==donor_map,'Existing private donor binding has changed')
        else:
            with tempfile.NamedTemporaryFile(mode='w',dir=folder,encoding='utf8',delete=False) as f:
                json.dump(donor_map,f,ensure_ascii=False,sort_keys=True,indent=2)
                f.write('\n')
                os.fchmod(f.fileno(),0o600)
            try:
                os.link(f.name,target)
            finally:
                os.unlink(f.name)
    previous=READ(EARLY/'private/FROZEN.json')
    check(previous['exposed_development_only'] is True and len(previous['rows'])==26,'Unexpected old experiment')
    overlap=Counter(c['domain'] for u,c in cards.items() if u in {r['uid'] for r in previous['rows']})
    early_hashes={READ(p)['request_sha256'] for p in (EARLY/'Propose/visible').glob('*/record.json')}
    check(len(early_hashes)==26,'Incomplete old proposer inventory')
    early_static={r['actor_request_sha256'] for r in READ(EARLY/'private/RESULTS.json')['rows'] if r['method']=='STATIC'}
    print(json.dumps({'preparation_donor_map_sha256':sha(donor_map),
                      'early_static_writer_matches_known_current':len(early_static & known_writers),
                      'missing_physical_tasks_under_original_independent_prep_policy':len(miss),
                      'parent_freeze':REGISTRATION,'static_request_and_control_inputs_freeze':binding,
                      'registered_dependency_files':len(checked_files),'exposed_roster':len(cards),'new_requests':0,
                      'full_static_request_unique':len({sha(w) for w in wires.values()}),
                      'physical_missing_preparation_unique':len(set(miss)), 'scope_by_benchmark':counts,
                      'original_inputs_by_archive':pathgroups,'exact_physical_preparation_sources_task_coverage':histories,
                      'existing_identical_branches':writer_functions, 'archive_census':scan,
                      'early_26_case_uid_overlap':overlap,
                      'early_proposal_wire_matches_current':len(early_hashes & {sha(w) for w in wires.values()})},
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main()
