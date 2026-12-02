"""Replay an exposed-only intervention using stored General-One preparations and writer receipts."""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import json
import os
import tempfile
from pathlib import Path
from runpy import run_path
import sqlite3
import sys

from closure_comparators import offline
from exception_rule import exception_axis
from qamc.common import parse_object
from receipts import receipt
from packet_outcomes import native
import review_contract
from wide_development import READ, ROOT, sha


HERE = Path(__file__).resolve().parent
DIRECT = ROOT / 'b2_direct_packet_v1'
OLD = ROOT / 'b2_fixed_content_closure_v1'
ARM = 'GENERAL_ONE'


def check(test, message):
    if not test:
        raise ValueError(message)


def rows_without_grades(blob, collection, fields):
    # Project in SQLite so grades and author labels never enter Python selection or reuse.
    columns = ', '.join("json_extract(value, '$." + key + "')" for key in fields)
    with sqlite3.connect(':memory:') as db:
        return db.execute(f"SELECT {columns} FROM json_each(?, ?) WHERE json_extract(value,'$.uid') LIKE 'rpeval/%'",
                          (blob, '$.' + collection)).fetchall()


def index_physical(folder):
    index = {}
    for path in (folder / 'visible').glob('*/record.json'):
        record = READ(path)
        unit = record['unit']
        if not unit['root_id'].startswith('rpeval/'):
            continue
        key = unit['root_id'], unit['method']
        check(key not in index, 'Repeated physical writer/preparation identity')
        index[key] = path
    return index


def packet_from_wire(wire):
    return json.loads(wire['messages'][1]['content'])


def self_check():
    personal = {'query': '我想调整饮食，有什么建议？'}
    flexible = '用户平时喜欢重口味，偶尔吃点清淡的。'
    check(exception_axis(personal, flexible) == 'flavor_intensity', 'Missing same-attribute alternative')
    for source in ('用户：喜欢重口味。\n助手：也能接受偶尔换换口味。',
                   '用户喜欢重口味，偶尔吃点鱼。', '用户喜欢重口味，偶尔吃点清淡的。花生绝不能碰。'):
        check(exception_axis(personal, source) is None, 'Admitted unsupported or mixed constraint')
    check(exception_axis({'query':'给我爸妈调整饮食'}, flexible) is None, 'Incorrect beneficiary')
    decision = {'decision':'WITHDRAW', 'preference_witness':'喜欢重口味', 'decision_witness':'吃点清淡',
                'independent_binding':False}
    check(review_contract.decision(json.dumps(decision),flexible)=='WITHDRAW', 'Invalid acceptance of quoted evidence')
    for raw, source in ((json.dumps({**decision,'independent_binding':True}), flexible),
                        (json.dumps({**decision,'decision_witness':'重口味'}), flexible),
                        (json.dumps(decision),'用户：我喜欢重口味。\n助手：你可以吃点清淡的。'),
                        ('{}', flexible)):
        check(review_contract.decision(raw, source)=='KEEP','Invalid quote or independent constraint must retain')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export-private', action='store_true', help='Freeze same-task writer and grade bindings locally.')
    args = parser.parse_args()
    sys.addaudithook(offline)
    self_check()
    driver = run_path(str(HERE.parent / DIRECT.name / 'trial.py'))
    original = READ(DIRECT / 'private/FROZEN.json')
    check(sha(original) == READ(HERE.parent / DIRECT.name / 'REGISTRATION.json')['freeze'], 'Unbound freeze')
    service = original['service']
    # Only this parent's fixed fully exposed roster is opened. No historical mixed-roster builds.
    cards = {u:{k:c[k] for k in ('task','sources','active','plan','prep_hashes')}
             for u,c in original['cards'].items() if c['domain']=='RPEval'}
    check(len(cards)==151 and all(u.startswith('rpeval/') for u in cards), 'Unexpected development panel')
    settled = (DIRECT / 'private/SETTLED.json').read_bytes()
    with sqlite3.connect(':memory:') as db:
        freeze, origins = db.execute("SELECT json_extract(?,'$.freeze'), json_extract(?,'$.physical_origins')",
                                     (settled, settled)).fetchone()
        traces = {uid:json.loads(trace) for uid,trace in db.execute(
            "SELECT key,json_extract(value,'$.GENERAL_ONE') FROM json_each(?,'$.traces') WHERE key LIKE 'rpeval/%'",
            (settled,))}
    check(freeze == sha(original) and cards.keys()==traces.keys(), 'Trace and roster differ')
    selected, enrolled, scope, axes = {}, {}, Counter(), Counter()
    for uid, card in cards.items():
        writer = traces[uid]['writer_packet']
        influence = writer['uses'].get('influence', {})
        votes = [k for k,v in influence.get('positions',{}).items() if v=='C']
        scope['necessary_votes_' + str(len(votes))] += 1
        if len(votes)!=1:
            continue
        mid, = votes
        enrolled[uid] = mid
        text = next(s['text'] for s in card['sources'] if s['memory_id']==mid)
        scope['sole_dialogue' if text.startswith('用户：') else 'sole_profile'] += 1
        axis = exception_axis(card['task'], text)
        if axis:
            selected[uid] = mid
            axes[axis] += 1
    # The roster/rule binding precedes accessing diagnostic strata, donor rows or answers.
    binding = sha([sha((HERE/'exception_rule.py').read_bytes()), sorted(selected.items())])
    strata = Counter(original['cards'][uid]['stratum'] for uid in selected)
    groups = len({original['cards'][uid]['group'] for uid in selected})
    sole_strata, sole_by_form = Counter(), Counter()
    for uid,t in traces.items():
        values=t['writer_packet']['uses'].get('influence',{}).get('positions',{}).values()
        if sum(v=='C' for v in values)==1:
            stratum = original['cards'][uid]['stratum']
            sole_strata[stratum] += 1
            mid = next(k for k, v in t['writer_packet']['uses']['influence']['positions'].items() if v == 'C')
            source = next(s['text'] for s in cards[uid]['sources'] if s['memory_id'] == mid)
            form = 'dialogue' if source.startswith('用户：') else 'profile'
            sole_by_form[stratum + '/' + form] += 1
    paths = {s:index_physical(DIRECT/s) for s in ('PacketPreparation','PacketWriter')}
    origins = {s:{(u,a):(du,da) for u,a,du,da,_ in entries} for s,entries in json.loads(origins).items()
               if s in paths}
    fields = ('uid','method','actor_request_sha256','actor_status','answer','answer_sha256')
    stored = {(u,a):(digest,status,answer,ad) for u,a,digest,status,answer,ad in rows_without_grades(settled,'rows',fields)}
    historical = (OLD/'private/STRICT_SETTLED.json').read_bytes()
    old_rows = {(u,a):(digest,status,answer,ad) for u,a,digest,status,answer,ad in rows_without_grades(historical,'rows',fields)}
    with sqlite3.connect(':memory:') as db:
        old_provenance = dict(db.execute("SELECT key,value FROM json_each(?,'$.writer_provenance') WHERE key LIKE 'rpeval/%'",
                                         (historical,)))
    old_physical = index_physical(OLD/'FixedClosedWriter')
    old_refs = READ(OLD/'private/QUALIFICATION.json')
    check(service==old_refs['service'], 'Historical service differs')
    counts = defaultdict(Counter)
    bindings = defaultdict(dict)
    def match(uid, wire, permissions, name, genealogy=False):
        got = counts[name]
        got['assigned'] += 1
        for donor in ('DIRECT','GENERAL_ONE','CLOSED_E','DYNAMIC'):
            old = donor in ('CLOSED_E','DYNAMIC')
            row = (old_rows if old else stored)[uid,donor]
            if row[0]!=sha(wire) or row[1]!='OK':
                continue
            if old and donor=='CLOSED_E':
                ref=json.loads(old_provenance[uid])
                path=old_physical[tuple(ref['physical'])] if 'physical' in ref else ref['path']
            elif old:
                path=old_refs['rows'][uid][donor]['writer_path']
            else:
                path=paths['PacketWriter'][origins['PacketWriter'][uid,donor]]
            physical = READ(Path(path) if Path(path).is_absolute() else ROOT.parents[1] / path)
            same_root = physical['unit']['root_id'] == uid
            if not same_root and genealogy:
                continue
            actual=receipt(str(path),wire,service)
            check(actual['status']=='OK', 'Invalid donor')
            candidate=driver['guarded_delivery'](actual['answer'],permissions,cards[uid]['sources'])
            got['assigned_exact_raw_writer'] += 1
            got['donor_physical_root_same'] += same_root
            check(all(sha(s[2])==s[3] for s in [stored[uid,'DIRECT'],stored[uid,ARM],old_rows[uid,'CLOSED_E'],
                                                  old_rows[uid,'DYNAMIC']] if s[1]=='OK'), 'Answer hash mismatch')
            priority = ('DIRECT','GENERAL_ONE','CLOSED_E','DYNAMIC')
            if name.startswith('all_sole'):
                priority = ('DIRECT','CLOSED_E','DYNAMIC','GENERAL_ONE')
            for label in priority:
                delivery = (old_rows if label in ('CLOSED_E','DYNAMIC') else stored)[uid,label]
                if delivery[1]=='OK' and delivery[2]==candidate:
                    got['exact_stored_rendered_answer'] += 1
                    bindings[name][uid] = {
                        'request_sha256':sha(wire), 'permission_sha256':sha(permissions),
                        'raw_sha256':sha(actual['answer']), 'answer_sha256':sha(candidate),
                        'raw_logical_arm':donor, 'delivery_logical_arm':label,
                        'physical_uid':physical['unit']['root_id'], 'physical_arm':physical['unit']['method'],
                        'physical_path':str((ROOT.parents[1]/path).resolve().relative_to(ROOT.parents[1].resolve())),
                        'physical_same_uid':same_root}
                    return label
            return None
        got['no_exact_writer'] += 1
        return None

    cascade = Counter()
    for uid,mid in selected.items():
        c=cards[uid]
        trace=traces[uid]
        prep=driver['proposal_request'](c, ARM)
        check(sha(prep)==c['prep_hashes'][ARM]==trace['prep_request_sha256'], 'Preparation mismatch')
        prep_path = paths['PacketPreparation'][origins['PacketPreparation'][uid,ARM]]
        check(READ(prep_path)['unit']['root_id'] == uid, 'Cross-task preparation')
        resp = receipt(str(prep_path), prep, service)
        proposal,statuses,close=driver['incumbent'](c,resp)
        wire,permissions,_=driver['deployed'](c,proposal,close)
        check(proposal==trace['proposal_packet'] and statuses==trace['prep_statuses'] and
              permissions==trace['permission_packet'] and sha(wire)==stored[uid,ARM][0], 'Baseline replay mismatch')
        parsed=parse_object(resp['answer'])
        modified=deepcopy(parsed)
        target=next(r for r in modified['influence']['rankings'] if r['memory_id']==mid)
        order=target['order'].strip().upper()
        check(order[0]=='C' and len(order)==3 and set(order)==set('ABC'), 'Vote cannot be demoted')
        target['order']=order[1:]+'C'
        altered={**resp,'answer':json.dumps(modified,ensure_ascii=False)}
        after,statuses2,close2=driver['incumbent'](c,altered)
        check(statuses==statuses2 and not after['uses']['influence']['hard_gate_open'] and
              not after['uses']['influence']['positions'] and
              all(after['uses'].get(k)==proposal['uses'].get(k) for k in ('grounding','expression')),
              'Unexpected change beyond influence recompile')
        cascade['original_rank_'+order] += 1
        cascade['source_has_grounding'] += mid in after['uses'].get('grounding',())
        cascade['source_has_expression'] += mid in after['uses'].get('expression',{})
        cascade['other_optional_positions_cleared'] += sum(v=='B' for v in proposal['uses']['influence']['positions'].values())
        cascade['recompiled_proposal_keeps_target_source'] += mid in {s['memory_id'] for s in after['history']}
        for name,arguments in [('lane_only',(False,)),('deployed',(close2,))]:
            revised,render,branch=driver['deployed'](c,after,*arguments)
            packet=packet_from_wire(revised)
            cascade[name+'_canonical_all_off'] += branch=='ALL_OFF'
            cascade[name+'_target_visible'] += mid in {s['memory_id'] for s in packet['history']}
            cascade[name+'_some_history_visible'] += bool(packet['history'])
            cascade[name+'_writer_changed'] += revised!=wire
            match(uid,revised,render,name)
        closed=driver['compiled_closed'](wire,packet_from_wire(wire))
        match(uid,closed,permissions,'forced_full_close_original_render')
        match(uid,closed,permissions,'forced_full_close_same_physical_root', genealogy=True)

    # Whole 55-vote eligibility is frozen independently of the narrow lexical diagnostics.
    review_wires = []
    private_rows = {}
    closed_donors = {}
    for uid, mid in sorted(enrolled.items()):
        card, trace = cards[uid], traces[uid]
        prep = driver['proposal_request'](card,ARM)
        check(sha(prep)==card['prep_hashes'][ARM], 'Unexpected preparation wire')
        pair = [review_contract.request(prep, arm, card, mid) for arm in ('ordinary','exception')]
        check(pair[0]['messages'][1] == pair[1]['messages'][1] and
              {k:v for k,v in pair[0].items() if k!='messages'} == {k:v for k,v in pair[1].items() if k!='messages'},
              'Unmatched review budgets or evidence')
        review_wires.append([uid,mid,*map(sha,pair)])
        model = driver['ext']
        wire = model.ADAPTIVE['wire'](model.BASE['ACTOR'],trace['writer_packet'],8192)
        check(sha(wire)==stored[uid,ARM][0], 'Open writer mismatch')
        rawpath = paths['PacketWriter'][origins['PacketWriter'][uid,ARM]]
        actual = receipt(str(rawpath), wire, service)
        row = stored[uid,ARM]
        check(actual['status'] == row[1], 'Open physical status changed')
        if row[1]=='OK':
            check(driver['guarded_delivery'](actual['answer'],trace['permission_packet'],card['sources'])==row[2]
                  and sha(row[2])==row[3], 'Open physical response differs from delivered answer')
        record = READ(rawpath)
        private_rows[uid] = {'sole_necessary_id':mid, 'open':{
            'status':row[1], 'request_sha256':row[0], 'answer_sha256':row[3],
            'permission_sha256':sha(trace['permission_packet']), 'raw_sha256':sha(actual['answer']) if row[1]=='OK' else None,
            'raw_logical_arm':ARM,'delivery_logical_arm':ARM,
            'physical_uid':record['unit']['root_id'],'physical_arm':record['unit']['method'],
            'physical_path':str(rawpath.resolve().relative_to(ROOT.parents[1].resolve())),
            'physical_same_uid':record['unit']['root_id']==uid}}
        closed = driver['compiled_closed'](wire,trace['writer_packet'])
        permissions = trace['permission_packet']
        closed_donors[uid]=match(uid,closed,permissions,'all_sole_close_original_render')
        match(uid,closed,permissions,'all_sole_close_same_physical_root', genealogy=True)
    review_binding = sha([sha((HERE/'review_contract.py').read_bytes()),review_wires])
    # Grade-free selection and donor choice are now complete for all 55, including nulls.
    scores = {}
    for blob in (settled, historical):
        for u,a,status,grade in rows_without_grades(blob,'rows',('uid','method','actor_status','scores')):
            if u in enrolled:
                scores[u,a] = {'actor_status':status, 'scores':json.loads(grade) if grade else {}}
    risk = defaultdict(Counter)
    for uid, label in closed_donors.items():
        card = original['cards'][uid]
        count = risk[card['stratum']]
        count['assigned'] += 1
        count['closed_answer_reusable'] += label is not None
        private_rows[uid]['closed'] = bindings['all_sole_close_original_render'].get(uid)
        private_rows[uid]['closed_same_physical_uid'] = bindings['all_sole_close_same_physical_root'].get(uid)
        private_rows[uid]['scores'] = {}
        both = True
        for track in ('DetailedJudge','Figure14Judge'):
            opened = native(card,scores[uid,ARM],track)
            closed = native(card,scores[uid,label],track) if label else None
            private_rows[uid]['scores'][track] = {'open':opened,'closed':closed}
            count[track + '/opened_scored'] += opened is not None
            count[track + '/closed_scored'] += closed is not None
            if opened is None or closed is None:
                both=False
                continue
            count[track + '/paired'] += 1
            count[track + '/positions'] += opened['positions']
            for field in ('primary','UPB','OPB','full_match'):
                if field in opened and field in closed:
                    count[track + '/' + field + '_open'] += opened[field]
                    count[track + '/' + field + '_close'] += closed[field]
            count[track + '/tasks_match_decrease'] += closed['primary'] < opened['primary']
            count[track + '/tasks_UPB_increase'] += closed.get('UPB',0) > opened.get('UPB',0)
        count['both_tracks_paired'] += both
    endpoint_map = {'schema':1, 'panel_freeze':freeze, 'review_request_freeze':review_binding, 'rows':private_rows}
    endpoints_digest = sha(endpoint_map)
    if args.export_private:
        folder = ROOT/HERE.name/'private'
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        ignore = folder/'.gitignore'
        if not ignore.exists():
            ignore.write_text('*\n', encoding='utf8')
        dest = folder/'REVIEW_ENDPOINTS.json'
        if dest.exists():
            check(READ(dest)==endpoint_map, 'An existing private endpoint map differs')
        else:
            with tempfile.NamedTemporaryFile(dir=folder, mode='w', encoding='utf8', delete=False) as tmp:
                json.dump(endpoint_map,tmp,ensure_ascii=False,sort_keys=True,indent=2)
                tmp.write('\n')
                os.fchmod(tmp.fileno(),0o600)
            try:
                os.link(tmp.name,dest)
            finally:
                os.unlink(tmp.name)
    print(json.dumps({'endpoint_map_sha256':endpoints_digest,'panel':'RPEval exposed development', 'study':freeze, 'new_model_calls':0,
                      'selection_sha256':binding,'selected_tasks':len(selected),'selected_source_groups':groups,
                      'scope':scope,'axis':axes,'postselection_strata':strata,'sole_vote_strata':sole_strata,'sole_vote_by_form':sole_by_form,
                      'review_wire_freeze':review_binding,'review_requests_prepared':2*len(review_wires),
                      'forced_close_all_sole_by_stratum':risk,'vote_and_compiler':cascade,'same_task_reuse':counts},ensure_ascii=False,sort_keys=True,indent=2))


if __name__=='__main__':
    main()
