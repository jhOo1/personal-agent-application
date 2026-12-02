"""Verify registered scorer requests and replay a complete native RPEval scoring track."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys

from closure_comparators import offline
from wide_development import READ, sha

HERE = Path(__file__).resolve().parent


class GradeBindings:
    def __init__(self, driver, pin, read_tracks=()):
        self.driver = driver
        self.pin = pin
        self.writer_session = driver['Draws'](pin, live=False)
        self.origins = self.writer_session.origins
        self.ledger = self.writer_session.ledger
        self.stats = self.writer_session.stats
        self.checks = {}
        self.read_tracks = frozenset(read_tracks)

    def stage(self, stage, jobs, score=False):
        if not score:
            if stage not in (self.driver['PREP'], self.driver['WRITE']):
                raise ValueError('Unexpected non-scoring request')
            return self.writer_session.stage(stage,jobs)
        digest = sha(self.pin)
        physical = {}
        for key, request in jobs.items():
            if request['model'] != self.pin['model'] or key[0] not in self.pin['cards']:
                raise ValueError('Unexpected scorer request')
            physical.setdefault(sha(request),(key,request))
        if len(physical)>self.pin['limits'][stage]:
            raise ValueError('Unexpected scoring budget')
        registered = self.driver['PRIVATE']/(stage+'_MANIFEST.json')
        checked = False
        if registered.exists():
            manifest = READ(registered)
            protocol = manifest['protocol']
            if protocol['registration']!=digest or protocol['model']!=self.pin['model']:
                raise ValueError('Different registered grading protocol')
            observed = {}
            for item in manifest['units']:
                unit, request = item['unit'], item['request']
                key = unit['root_id'], unit['method']
                digest = sha(request)
                if (unit['stage']!=stage or unit['protocol_sha256']!=sha(protocol)
                        or digest in observed or physical.get(digest)!=(key,request)):
                    raise ValueError('Scoring request does not correspond to the expected delivered answer')
                observed[digest] = key
            if observed.keys()!=physical.keys():
                raise ValueError('Missing or additional physical scoring request')
            checked = True
        self.checks[stage] = {'logical_slots':len(jobs),'unique_physical_requests':len(physical),
                              'same_request_reuse':len(jobs)-len(physical),
                              'registered_manifest_matches':checked}
        if stage in self.read_tracks:
            if not checked:
                raise ValueError('No registered manifest for requested track')
            return self.writer_session.stage(stage, jobs, score=True)
        # Traverse the request construction while leaving other grades unread.
        return {key:{'status':'AUDIT_ONLY','answer':None,'request_sha256':sha(request)}
                for key,request in jobs.items()}


def readiness(driver, track):
    manifest = driver['PRIVATE'] / (track + '_MANIFEST.json')
    if not manifest.is_file():
        return {'status': 'not_registered'}
    expected = len(READ(manifest)['units'])
    paths = (driver['RUN'] / track / 'visible').glob('*/record.json')
    counts = Counter(READ(path)['status'] for path in paths)
    terminal = sum(counts.values()) - counts['PENDING_DELIVERY_UNKNOWN']
    return {'status': 'ready' if terminal == expected else 'incomplete',
            'registered_requests': expected, 'terminal_receipts': terminal,
            'receipt_status': counts}


def rpe_readout(pin, delivered, track):
    from packet_outcomes import DIRECT, FRESH, GENERAL, matched, native
    from composition_replay import historical_rpe

    cards = [card for card in pin['cards'].values() if card['domain'] == 'RPEval']
    histories, _, _ = historical_rpe(pin['cards'])
    cells = histories[track]
    paired_rows = {}
    for row in delivered['rows']:
        if row['benchmark'] == 'RPEval':
            key = row['uid'], row['method']
            paired_rows[key] = row
            cells[key] = native(pin['cards'][row['uid']], row, track)
    slices = {'all': cards}
    for stratum in sorted({card['stratum'] for card in cards}):
        slices[stratum] = [card for card in cards if card['stratum'] == stratum]
    def compare(subset, arms):
        return matched(subset, {track: cells}, arms)

    # This post-hoc breakdown describes outcomes on the actual writer inputs.
    # It is not an exposure intervention or a new way to route tasks.
    diagnostic_cards = {}
    for card in cards:
        uid = card['uid']
        general, direct = (paired_rows[uid, arm] for arm in FRESH)
        if card['stratum'] == 'all_A':
            only_direct = (direct['use_channels'].get('influence', {}).get('hard_gate_open') is True
                           and general['use_channels'].get('influence', {}).get('hard_gate_open') is not True)
            name = 'all_A_direct_only_influence' if only_direct else 'all_A_other'
        elif card['stratum'] == 'contains_C' and set(direct['visible_ids']) < set(general['visible_ids']):
            name = 'contains_C_direct_strictly_fewer_sources'
        else:
            continue
        diagnostic_cards.setdefault(name, []).append(card)
    diagnostics = {}
    for name, subset in diagnostic_cards.items():
        common = [card for card in subset if all(cells.get((card['uid'], arm)) is not None for arm in FRESH)]
        delta_by_group = Counter()
        for card in common:
            uid = card['uid']
            delta_by_group[card['group']] += cells[uid, DIRECT]['primary'] - cells[uid, GENERAL]['primary']
        total = sum(delta_by_group.values())
        omitted = [total - delta for delta in delta_by_group.values()]
        diagnostics[name] = {'compared': compare(subset, FRESH),
                             'match_delta_leave_one_group_range': [min(omitted), max(omitted)] if omitted else None,
                             'common_visible_source_slots': {
                                 arm: sum(len(paired_rows[card['uid'], arm]['visible_ids']) for card in common)
                                 for arm in FRESH}}

    return {'track': track,
            'subsets': {name: compare(subset, FRESH) for name, subset in slices.items()},
            'writer_exposure_diagnostics': diagnostics,
            'same_case_references': {arm: compare(cards, (*FRESH, arm))
                                     for arm in ('DELIVER', 'NATIVE', 'RPR_PAPER_FULL', 'MEMGATE')
                                     if any((card['uid'], arm) in cells for card in cards)},
            'unscored_tasks': {arm: sum(cells.get((card['uid'], arm)) is None for card in cards)
                               for arm in (GENERAL, DIRECT)}}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--read-rpe', choices=('DetailedJudge', 'Figure14Judge'))
    parser.add_argument('--admission-inventory', action='store_true')
    args = parser.parse_args()
    if args.admission_inventory and not args.read_rpe:
        parser.error('--admission-inventory requires --read-rpe')
    sys.addaudithook(offline)
    driver=run_path(str(HERE/'trial.py'))
    pin=READ(driver['PIN'])
    if sha(pin)!=READ(driver['REG'])['freeze']:
        raise ValueError('Wrong frozen trial')
    if args.read_rpe:
        ready = readiness(driver, args.read_rpe)
        if ready['status'] != 'ready':
            print(json.dumps({'track': args.read_rpe, **ready}, indent=2))
            return
    elif not (driver['PRIVATE']/'DetailedJudge_MANIFEST.json').is_file():
        print(json.dumps({'status':'waiting_for_terminal_writer_stage'}))
        return
    capture=GradeBindings(driver,pin,(args.read_rpe,) if args.read_rpe else ())
    delivered=driver['execute'](pin,capture)
    if len(delivered['rows'])!=432:
        raise ValueError('Missing logical writer slot')
    status=Counter()
    for row in delivered['rows']:
        if row['actor_status']=='OK' and sha(row['answer'])!=row['answer_sha256']:
            raise ValueError('Renderer does not reproduce scored answer')
        status[row['benchmark']+'/'+row['method']+'/'+row['actor_status']]+=1
    result = {'study':sha(pin),'writer_status':status,'scorers':capture.checks,
              'new_cloud_requests_for_audit':0}
    if args.read_rpe:
        result.update(readiness=ready, rpe=rpe_readout(pin, delivered, args.read_rpe))
    if args.admission_inventory:
        from admission_inventory import admission_inventory
        result['admission_inventory'] = admission_inventory(driver, pin, delivered, args.read_rpe)
    print(json.dumps(result,sort_keys=True,indent=2))


if __name__=='__main__':
    main()
