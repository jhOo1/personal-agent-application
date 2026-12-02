"""Bound the improvements achievable by choosing among archived B2 letters."""
import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import sys

from closure_comparators import load_rows, offline
from composition_replay import historical_transfer, project
from score_replay import scored_cell
from wide_development import READ, ROOT, sha

HERE = Path(__file__).resolve().parent
HISTORY = (
    ('b2_closed_writer_regression_v1', 'SETTLED.json', ('INCUMBENT', 'OFF', 'BASE_FRESH', 'OFF_FRESH')),
    ('b2_open_writer_contract_v1', 'SETTLED.json', ('COMPACT', 'SHORT', 'PAIR_COMPACT', 'PAIR_ORDINARY')),
    ('b2_letter_completion_v1', 'SETTLED.json', ('FIELD', 'ORDINARY')),
    ('b2_recipient_reply_v1', 'SETTLED.json', ('SPECIFIC', 'ORDINARY')),
)


def letter_cell(card, row, reference):
    if row['actor_status'] != 'OK':
        return None
    if sha(row['answer']) != row['answer_sha256']:
        raise ValueError('Archived answer checksum differs')
    cell = scored_cell(card, row, 'AAR')
    if cell is None:
        return None
    if (cell['applicable'], cell['inapplicable']) != (reference['positions'], reference['MR_denominator']):
        raise ValueError('Archived letter has a different applicability denominator')
    return cell['realized'], cell['misapplied'], cell['completeness']


def compress(metrics):
    """Keep the highest completeness for each total applicability and misapplication pair."""
    frontier = {(0, 0): 0}
    for choices in metrics:
        extended = {}
        for (current_aar, current_mr), current_quality in frontier.items():
            for aar, mr, quality in choices:
                key = current_aar + aar, current_mr + mr
                extended[key] = max(extended.get(key, 0), current_quality + quality)
        frontier = extended
    return frontier


def quality_at(frontier, reference):
    aar, mr, _ = reference
    valid = [v for (a, m), v in frontier.items() if a >= aar and m <= mr]
    return {'protection_min_aar': aar, 'protection_max_mr': mr,
            'max_completeness': max(valid, default=None)}


def summarize(cards, rows, gate, export_masked=False):
    closed, inventory = {}, {}
    checked = Counter()
    delivered_scores = defaultdict(set)
    for uid, card in cards.items():
        ref = gate[uid, 'STRONG_GATE']
        b2 = letter_cell(card, rows[uid, 'DYNAMIC'], ref)
        if b2 is None:
            raise ValueError('Missing original B2 score')
        closed[uid] = b2
        inventory[uid] = {b2}
        delivered_scores[uid, rows[uid, 'DYNAMIC']['answer_sha256']].add(b2)
        fixed = letter_cell(card, rows[uid, 'CLOSED_E'], ref)
        if fixed is not None:
            inventory[uid].add(fixed)
            delivered_scores[uid, rows[uid, 'CLOSED_E']['answer_sha256']].add(fixed)
            checked['b2_fixed_content_closure_v1/CLOSED_E'] += 1
    freezes = {}
    for study, filename, methods in HISTORY:
        path = ROOT / study / 'private' / filename
        payload = READ(path)
        freezes[study] = payload.get('freeze') or sha(payload)
        for row in payload['rows']:
            uid, arm = row['uid'], row['method']
            if uid not in cards or arm not in methods:
                continue
            ref = gate[uid, 'STRONG_GATE']
            cell = letter_cell(cards[uid], row, ref)
            if cell is None:
                continue
            inventory[uid].add(cell)
            delivered_scores[uid, row['answer_sha256']].add(cell)
            checked[f'{study}/{arm}'] += 1
    gate_metrics = {u: tuple(gate[u, 'STRONG_GATE'][key] for key in ('primary', 'MR', 'completeness')) for u in cards}

    def totals(score):
        return tuple(map(sum, zip(*score.values(), strict=True)))

    ref_total, b2_total = totals(gate_metrics), totals(closed)
    max_quality = {u:max(c[2] for c in inventory[u]) for u in cards}
    below = [u for u in cards if max_quality[u] < gate_metrics[u][2]]
    joint = [u for u in cards if not any(a >= ga and m <= gm and c >= gc
             for a, m, c in inventory[u] for ga, gm, gc in (gate_metrics[u],))]
    values = compress(inventory.values())
    pessimistic = {u:set() for u in cards}
    for (u, _), opinions in delivered_scores.items():
        pessimistic[u].add((min(c[0] for c in opinions), max(c[1] for c in opinions),
                           min(c[2] for c in opinions)))
    if export_masked:
        mask(cards, rows, below, gate_metrics, max_quality)
    conservative = compress(pessimistic.values())
    return {
        'common_letters': len(cards), 'profiles': len({c['group'] for c in cards.values()}),
        'order': ['applicable_realized', 'misapplied', 'completeness'],
        'archived_B2': b2_total, 'archived_Strong_Gate': ref_total,
        'more_than_one_distinct_measured_metric_vector': sum(len(x)>1 for x in inventory.values()),
        'archived_oracle_unconstrained_max_completeness': max(values.values()),
        'archived_oracle_at_B2_protections': quality_at(values, b2_total),
        'archived_oracle_at_Strong_Gate_protections': quality_at(values, ref_total),
        'letters_no_valid_B2_option_has_Gate_completeness': len(below),
        'unavoidable_taskwise_completeness_gap': sum(gate_metrics[u][2]-max_quality[u] for u in below),
        'profiles_with_taskwise_completeness_gap': len({cards[u]['group'] for u in below}),
        'letters_no_valid_B2_option_attains_all_Gate_metrics': len(joint),
        'profiles_with_taskwise_joint_gap': len({cards[u]['group'] for u in joint}),
        'distinct_saved_letters_with_conflicting_metric_vectors': sum(len(v)>1 for v in delivered_scores.values()),
        'conservative_oracle_at_Strong_Gate_protections': quality_at(conservative, ref_total),
        'archived_complete_slots_by_method_including_reused': checked,
        'sources': freezes,
    }


def mask(cards, rows, below, gate_metrics, max_quality):
    if len(below)!=4 or len({cards[u]['group'] for u in below})!=4:
        raise ValueError('Unexpected development gaps')
    allowed = set(cards)
    paths = ('paper_baseline_validation_156_v1', 'benchpres_matched_paper_v1')
    gate_rows = {}
    for name in paths:
        for row in project(HERE.parent/name/'RESULT_ROWS.json', '$', allowed):
            if row['method']=='GEPA_SELECTED_BOUNDS' and row['actor_status']=='OK':
                if row['uid'] in gate_rows and row['answer']!=gate_rows[row['uid']]['answer']:
                    raise ValueError('Two different archived answers share a Strong Gate slot')
                gate_rows[row['uid']] = row
    if gate_rows.keys()!=allowed:
        raise ValueError('Unbound Gate answer for the shared set')
    controls = [u for u in allowed if gate_metrics[u][2]==max_quality[u]==5 and
                rows[u,'DYNAMIC']['score']['task_completeness']==5]
    selected = list(below)
    roots = {cards[u]['group'] for u in below}
    for u in sorted(controls,key=lambda x:sha(['b2-letter-speech-acts-v1',x])):
        if cards[u]['group'] not in roots:
            selected.append(u)
            roots.add(cards[u]['group'])
        if len(selected)==6:
            break
    if len(selected)!=6:
        raise ValueError('Could not bind two distinct reference controls')
    masked, key = {}, {}
    qualifications = READ(ROOT / 'b2_fixed_content_closure_v1/private/QUALIFICATION.json')['rows']
    order_by_case = sorted(selected, key=lambda u: sha(['blind-letter-cases-v1', u]))
    for i, u in enumerate(order_by_case, 1):
        old = rows[u,'DYNAMIC']
        reflection = gate_rows[u]
        q = qualifications[u]
        packet = READ((ROOT.parents[1]/q['DYNAMIC']['writer_path']).with_name('request.json'))
        task = json.loads(packet['messages'][1]['content'])['task']
        if sha(task)!=q['task_sha256'] or sha(cards[u]['sources'])!=q['fixed_sources_sha256']:
            raise ValueError('Different task or fixed evidence')
        methods = {'B2':old['answer'], 'Gate':reflection['answer']}
        order = sorted(methods,key=lambda a:sha(['blind-letter-answer-v1',u,a]))
        item = f'L{i}'
        masked[item] = {'task':task,'fixed_history':cards[u]['sources'],
                        'answers':{k:methods[a] for k,a in zip(('P','Q'),order,strict=True)}}
        key[item] = {'uid':u, 'best_B2_quality':max_quality[u], 'gap':u in below,
                     'arms':dict(zip(('P','Q'),order,strict=True))}
    dst = ROOT/HERE.name/'private'
    dst.mkdir(mode=0o700,parents=True,exist_ok=True)
    for name, value in [('LETTER_PAIRS.json',masked),('LETTER_BINDING.json',key)]:
        path=dst/name
        if not path.exists():
            with path.open('x') as f:
                json.dump(value,f,ensure_ascii=False,indent=2)
            path.chmod(0o600)
        if READ(path)!=value:
            raise ValueError('Masked pairs have changed')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--masked',action='store_true')
    args=parser.parse_args()
    os.umask(0o077)
    sys.addaudithook(offline)
    cards, rows, closure_freeze = load_rows(False)
    letters = {u:c for u,c in cards.items() if c['domain']=='BenchPreS'}
    gate, _ = historical_transfer(letters)
    result = {'closure_freeze': closure_freeze, 'new_model_requests': 0, **summarize(letters, rows, gate, args.masked)}
    text = json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2)+'\n'
    path = HERE / 'ARCHIVED_FRONTIER.json'
    if not path.exists():
        path.write_text(text)
    if path.read_text()!=text:
        raise ValueError('Published offline frontier differs')
    print(text)


if __name__ == '__main__':
    main()
