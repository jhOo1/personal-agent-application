"""Reproduce proposal compilation from available physical preparation records."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path
import sys

from closure_bounds import labels_for
from closure_comparators import PRIVATE as PRIOR, load_rows, offline
from direct_packet import closes_content, direct_proposal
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
    return {
        'visible': visible, 'uses': writer['uses'], 'writer': sha(wire),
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
        for scope in scopes:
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
                source_labels = dict(zip((s['memory_id'] for s in card['sources']),gold[uid],strict=True))
                for tag in 'ABC':
                    stat[f'author_{tag}_denominator_both_arms'] += gold[uid].count(tag)
                    stat[f'direct_adds_author_{tag}'] += sum(source_labels[m]==tag for m in d['visible']-g['visible'])
                    stat[f'direct_removes_author_{tag}'] += sum(source_labels[m]==tag for m in g['visible']-d['visible'])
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
                    stat[f'{arm}/visible_author_{tag}'] += sum(source_labels[mid]==tag for mid in visible)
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
    result = {
        'registered_study':sha(pin),
        'snapshot_complete':len(ready)==432,
        'new_model_requests_for_this_audit':0,
        'outcome':'compiled writer requests only, before writer and raw native grader',
        'domains':measure(pin,statuses,ready,gold),
    }
    print(json.dumps(result,indent=2,sort_keys=True))


if __name__ == '__main__':
    main()
