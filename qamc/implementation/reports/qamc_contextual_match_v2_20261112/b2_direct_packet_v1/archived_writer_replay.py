"""Read-only historical replay for new preparations that reproduce complete older writer wires."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path
import sys

from closure_comparators import PRIVATE as OLD, load_rows, offline
from preparation_readout import read_preparations
from receipts import receipt
from regression import guarded_delivery
from score_replay import TRACKS, scored_cell
from wide_development import READ, sha

HERE = Path(__file__).resolve().parent
NEW = ('GENERAL_ONE', 'DIRECT')
ORIGINS = ('DYNAMIC', 'CLOSED_E')  # Precedence fixed without checking outcomes.


def replay(checked, dataset, old_dataset, archive, provenance, traces, service):
    uid, arm = checked
    card = dataset[uid]
    compiler = traces[uid, arm]
    matches = []
    for origin in ORIGINS:
        row = archive[uid, origin]
        if compiler['writer'] != row['actor_request_sha256']:
            continue
        if origin == 'DYNAMIC':
            path = provenance['qualification']['rows'][uid][origin]['writer_path']
        else:
            origin_record = provenance['settled']['writer_provenance'][uid]
            path = origin_record.get('path')
            if 'physical' in origin_record:
                path = provenance['physical'][tuple(origin_record['physical'])]
        if not path:
            raise ValueError('Matching archive writer has no receipt')
        actual = receipt(path, compiler['writer_wire'], service)
        if row['actor_status'] != actual['status']:
            raise ValueError('Archived delivery status differs from the recorded physical writer')
        if actual['status'] != 'OK':
            matches.append(('prior_writer_failed', origin))
            continue
        raw = actual['answer']
        final = guarded_delivery(raw, compiler['permissions_packet'], card['sources'])
        if final != row['answer']:
            matches.append(('different_delivery_after_render', origin))
            continue
        if sha(final) != row['answer_sha256']:
            raise ValueError('Old delivery changed')
        for field in ('domain', 'stratum', 'sources', 'positions', 'score_frames'):
            if old_dataset[uid].get(field) != card.get(field):
                raise ValueError('Different fixed task, candidates or grading frame')
        matches.append(('identical_writer_and_delivery', origin))
    return matches


def metrics(cards, rows, matched, trace_inputs, physical_status):
    out = defaultdict(Counter)
    paired = defaultdict(lambda: {a: Counter() for a in NEW})
    for uid, card in cards.items():
        domain = card['domain']
        stratum = card['stratum']
        scopes = ('all', domain, domain+'/'+stratum)
        for scope in scopes:
            counts = out[scope]
            counts['allocated'] += 1
            chosen = {}
            for arm in NEW:
                key = uid, arm
                if key not in trace_inputs:
                    continue
                counts[arm+'/terminal_preparation'] += 1
                if physical_status[key] != 'OK':
                    counts[arm+'/failed_preparation_not_replayed'] += 1
                    continue
                matches = matched[key]
                if len(matches) > 1:
                    counts[arm+'/multiple_origin_matches'] += 1
                if not matches:
                    counts[arm+'/no_exact_old_writer'] += 1
                    continue
                # Failed or output-changing policy renders are counted before consulting grades.
                status, origin = matches[0]
                counts[arm+'/'+status] += 1
                if status == 'identical_writer_and_delivery':
                    counts[arm+'/selected_origin/'+origin] += 1
                    chosen[arm] = rows[uid, origin]
            if len(chosen) != len(NEW):
                continue
            counts['paired_exact_old_deliveries'] += 1
            counts['same_old_delivery_arms'] += chosen[NEW[0]]['answer_sha256'] == chosen[NEW[1]]['answer_sha256']
            for track in TRACKS[domain]:
                vals = {a: scored_cell(card, chosen[a], track) for a in NEW}
                if any(v is None for v in vals.values()):
                    continue
                counts[f'{track}/paired_grade'] += 1
                for a,v in vals.items():
                    paired[scope+'/'+track][a].update(v)
    return dict(out), dict(paired)


def main():
    sys.addaudithook(offline)
    driver = run_path(str(HERE/'trial.py'))
    pin = READ(driver['PIN'])
    if sha(pin) != READ(driver['REG'])['freeze']:
        raise ValueError('New preparation freeze changed')
    old_cards, old_rows, old_freeze = load_rows(False)
    if old_freeze != pin['original_panel'] or set(old_cards) != set(pin['cards']):
        raise ValueError('Historical endpoints are not registered for the same task cohort')
    checked = {
        'qualification': READ(OLD/'QUALIFICATION.json'),
        'settled': READ(OLD/'STRICT_SETTLED.json'),
    }
    old_pin = READ(OLD/'STRICT_FROZEN.json')
    physical = {}
    for path in (OLD.parent/'FixedClosedWriter/visible').glob('*/record.json'):
        rec = READ(path)
        unit = rec['unit']
        key = unit['root_id'], unit['method']
        if key in physical or unit['root_id'] not in old_cards:
            raise ValueError('Unexpected old writer identity')
        physical[key] = str(path.resolve())
    if len(physical) != old_pin['limits']['FixedClosedWriter'] or old_pin['service'] != pin['service']:
        raise ValueError('Incomplete or different-service historical ledger')
    checked['physical'] = physical
    statuses, ready = read_preparations(driver, pin)
    results = {k: replay(k,pin['cards'],old_cards,old_rows,checked,ready,pin['service'])
               for k in ready if statuses[k]=='OK'}
    counts, scores = metrics(pin['cards'],old_rows,results,ready,statuses)
    result = {
        'study': sha(pin), 'archived_study': old_freeze,
        'comparison_type': 'registered historical outputs for exact writer and equivalent actual rendering',
        'new_cloud_requests': 0,
        'new_trial_outcome_available': False,
        'terminal_preparations': len(ready),
        'attached_deliveries': counts,
        'historical_metrics_only': scores,
    }
    print(json.dumps(result,indent=2,sort_keys=True))


if __name__ == '__main__':
    main()
