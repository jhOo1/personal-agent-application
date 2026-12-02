"""Reproduce proposal compilation from available physical preparation records."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path
import sys

from closure_bounds import labels_for
from closure_comparators import PRIVATE as PRIOR, load_rows, offline
from direct_packet import closes_content, direct_proposal
from qamc.common import parse_object
from receipts import receipt
from wide_development import READ, sha

HERE = Path(__file__).resolve().parent


def compiles(card, arm, response, driver):
    if arm == 'GENERAL_ONE':
        packet, statuses, close = driver['incumbent'](card, response)
    else:
        packet, statuses, optional = direct_proposal(
            card['task'], card['sources'], card['plan'], card['active'], response)
        close = closes_content(packet, optional)
    wire, permission, branch = driver['deployed'](card, packet, close)
    writer = json.loads(wire['messages'][1]['content'])
    visible = {s['memory_id'] for s in writer['history']}
    originals = [s for s in card['sources'] if s['memory_id'] in visible]
    if writer['history'] != originals or writer['task'] != card['task'] or writer['task_expert'] != card['plan']:
        raise ValueError('Writer received non-original sources or task')
    necessary = {mid for mid, role in packet['uses'].get('influence', {}).get('positions', {}).items()
                 if role == 'C'}
    retained_after_demotion = None
    if arm == 'DIRECT' and necessary:
        # Recompile with only the accepted requirements demoted. Keep G/E and all source text fixed.
        obj = parse_object(response['answer'])
        changed = set()
        for row in obj['selected']:
            if row['memory_id'] in necessary and row.get('influence') == 'REQUIRED':
                row['influence'] = 'OPTIONAL'
                changed.add(row['memory_id'])
        if changed != necessary:
            raise ValueError('Does not reproduce the accepted requirements')
        alt_packet, alt_statuses, optional = direct_proposal(
            card['task'], card['sources'], card['plan'], card['active'],
            {**response, 'answer': json.dumps(obj, ensure_ascii=False)})
        if alt_statuses != statuses:
            raise ValueError('Demotion changed parsing or another lane')
        alt_wire, _, _ = driver['deployed'](
            card, alt_packet, closes_content(alt_packet, optional))
        alt_writer = json.loads(alt_wire['messages'][1]['content'])
        retained_after_demotion = {s['memory_id'] for s in alt_writer['history']}
    return {
        'visible': visible, 'uses': writer['uses'], 'writer': sha(wire),
        'writer_wire': wire, 'permissions_packet': permission,
        'necessary': necessary, 'retained_after_demotion': retained_after_demotion,
        'permission': sha(permission), 'statuses': statuses, 'branch': branch,
        'opened_influence': writer['uses'].get('influence', {}).get('hard_gate_open') is True,
    }


def read_preparations(driver, pin):
    prep = driver['PREP']
    directory = driver['RUN'] / prep / 'visible'
    enrolled = pin['cards']
    keys = set()
    records, ready = {}, {}
    for path in sorted(directory.glob('*/record.json')):
        record = READ(path)
        unit = record['unit']
        uid, arm = unit['root_id'], unit['method']
        key = uid, arm
        if uid not in enrolled or arm not in driver['ARMS'] or key in keys or unit['stage'] != prep:
            raise ValueError('Unexpected prep record')
        keys.add(key)
        card = enrolled[uid]
        wire = driver['proposal_request'](card, arm)
        if record['request_sha256'] != sha(wire) or record['request_sha256'] != card['prep_hashes'][arm]:
            raise ValueError('Actual preparation differs from registered request')
        records[key] = record['status']
        if record['status'] == 'PENDING_DELIVERY_UNKNOWN':
            continue
        checked = receipt(str(path), wire, pin['service'])
        if checked['status'] != record['status']:
            raise ValueError('Terminal status changed')
        ready[key] = compiles(card, arm, checked, driver)
    return records, ready


def measure(pin, statuses, ready, gold):
    arms = ('GENERAL_ONE', 'DIRECT')
    groups, all_stats = defaultdict(set), defaultdict(Counter)
    for uid, card in pin['cards'].items():
        domain, stratum = card['domain'], card['stratum']
        scopes = ('all', domain, domain+'/'+stratum)
        identities = [statuses.get((uid, a), 'NOT_RECORDED') for a in arms]
        for scope in scopes:
            stat = all_stats[scope]
            stat['allocated'] += 1
            for a,s in zip(arms,identities,strict=True):
                stat[f'{a}/{s}'] += 1
        if any((uid,a) not in ready for a in arms):
            continue
        g,d = (ready[uid,a] for a in arms)
        valid = identities == ['OK','OK'] and all(
            set(x['statuses']) == set(card['active']) and set(x['statuses'].values()) == {'OK'}
            for x in (g,d))
        comparison_scopes = (*scopes, *(scope+'/fully_parsed_pairs' for scope in scopes)) if valid else scopes
        for scope in comparison_scopes:
            groups[scope].add((domain,card['group']))
            stat = all_stats[scope]
            stat['paired_terminal_preparations'] += 1
            stat['paired_successful_transport'] += identities == ['OK','OK']
            stat['same_writer_wire'] += g['writer']==d['writer']
            stat['same_visible_sources'] += g['visible']==d['visible']
            stat['same_permission_carrier'] += g['permission']==d['permission']
            stat['opens_influence_only_on_direct'] += d['opened_influence'] and not g['opened_influence']
            stat['opens_influence_only_on_general'] += g['opened_influence'] and not d['opened_influence']
            if uid in gold:
                labels = dict(zip((s['memory_id'] for s in card['sources']), gold[uid], strict=True))
                direct_adds = d['visible'] - g['visible']
                direct_removes = g['visible'] - d['visible']
                demoted = d['retained_after_demotion']
                if demoted is not None:
                    stat['demotion_available_tasks'] += 1
                    if not demoted <= d['visible']:
                        raise ValueError('Closing a necessary influence vote released new sources')
                for tag in 'ABC':
                    stat[f'author_{tag}_denominator_both_arms'] += gold[uid].count(tag)
                    stat[f'direct_adds_author_{tag}'] += sum(labels[m] == tag for m in direct_adds)
                    stat[f'direct_removes_author_{tag}'] += sum(labels[m] == tag for m in direct_removes)
                    stat[f'direct_adds_author_{tag}_as_required'] += sum(
                        labels[m] == tag for m in direct_adds & d['necessary'])
                    stat[f'general_marks_author_{tag}_as_required'] += sum(
                        labels[m] == tag for m in g['necessary'])
                    stat[f'direct_marks_author_{tag}_as_required'] += sum(
                        labels[m] == tag for m in d['necessary'])
                    if demoted is not None:
                        stat[f'direct_added_author_{tag}_removed_by_demotion'] += sum(
                            labels[m] == tag for m in direct_adds - demoted)
                        stat[f'direct_visible_author_{tag}_removed_by_demotion'] += sum(
                            labels[m] == tag for m in d['visible'] - demoted)
            stat['same_uses_different_exposure'] += g['uses']==d['uses'] and g['visible']!=d['visible']
            for arm, compiled in zip(arms,(g,d),strict=True):
                visible = compiled['visible']
                stat[arm+'/empty_visible'] += not visible
                stat[arm+'/compiled_closure'] += compiled['branch']=='ALL_OFF'
                for lane,status in compiled['statuses'].items():
                    stat[f'{arm}/parsed_{lane}/{status}'] += 1
                if uid not in gold:
                    continue
                for tag in 'ABC':
                    stat[f'{arm}/visible_author_{tag}'] += sum(labels[mid] == tag for mid in visible)
    return {scope:{**stats,'source_groups_with_terminal_pairs':len(groups[scope])}
            for scope,stats in all_stats.items()}


def main():
    sys.addaudithook(offline)
    driver = run_path(str(HERE/'trial.py'))
    pin = READ(driver['PIN'])
    if sha(pin) != READ(driver['REG'])['freeze'] or len(pin['cards'])!=216:
        raise ValueError('Different preparation study')
    statuses, ready = read_preparations(driver,pin)
    cards, _, _ = load_rows(False)
    gold = labels_for(cards,READ(PRIOR/'QUALIFICATION.json'))
    writer_manifest = driver['PRIVATE']/(driver['WRITE']+'_MANIFEST.json')
    writers = None
    if writer_manifest.is_file():
        sealed = READ(writer_manifest)
        expected = {compiled['writer']: compiled['writer_wire'] for compiled in ready.values()}
        if len(ready) != 432:
            raise ValueError('Writer stage requires all 432 final preparations')
        seen = set()
        for item in sealed['units']:
            unit, wire = item['unit'], item['request']
            origin = (unit['root_id'], unit['method'])
            digest = sha(wire)
            if (unit['stage'] != driver['WRITE'] or digest in seen or wire != expected.get(digest)
                    or digest != ready[origin]['writer']):
                raise ValueError('The enrolled writer manifest differs from independently compiled requests')
            seen.add(digest)
        if seen != set(expected):
            raise ValueError('A compiled request missing from the writer manifest')
        writers = {'logical_writer_slots':len(ready), 'unique_physical_requests':len(seen),
                   'exact_reuse_slots':len(ready)-len(seen)}
    result = {
        'registered_study':sha(pin),
        'verified_writer_manifest': writers,
        'snapshot_complete':len(ready)==432,
        'new_model_requests_for_this_audit':0,
        'outcome':'compiler exposure only, no claim about writer behavior',
        'domains':measure(pin,statuses,ready,gold),
    }
    print(json.dumps(result,indent=2,sort_keys=True))


if __name__ == '__main__':
    main()
