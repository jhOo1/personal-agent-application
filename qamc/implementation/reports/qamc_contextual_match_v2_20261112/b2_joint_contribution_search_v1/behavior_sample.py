"""A pre-score, exposure-based behavioral contrast for BASE and BUDGET only."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
RUNS = HERE.parents[2] / 'runs' / HERE.parent.name
PRIVATE = RUNS / HERE.name / 'private'
PARENT = RUNS / 'b2_direct_packet_v1/private'
PARENT_DIGEST = '0627e4e17244ab398724352e4800f78f239bbbfd79f112edb77c6d3f17d73a9e'
JOINT_DIGEST = '58ef5c4992692d1170e90f06133bcc8d53f601d04eba847439dab94e0b1a131f'

if __name__ == '__main__' and 'JOINT_BEHAVIOR_ENV' not in os.environ:
    script = HERE / 'trial.sh'
    command = script.read_text()
    line = 'script="$1/joint_trial.py"'
    if command.count(line) != 1:
        raise ValueError('Registered environment not found')
    os.environ['JOINT_BEHAVIOR_ENV'] = '1'
    os.execvp('bash', ['bash', '-c', command.replace(line, 'script="$1/behavior_sample.py"'), str(script), *sys.argv[1:]])

from mechanism import labels, offline, require
from joint_contribution_policy import budget_packet
from wide_development import READ, sha

# Use the existing atomic file writer, which refuses to replace nonidentical artifacts.
freeze = run_path(str(HERE.parent / 'b2_rpe_released_memadapter_v1/behavior_contrast.py'))['freeze']
FOLDER = PRIVATE / 'budget_behavior'
PLAN = FOLDER / 'assignment.json'


def select(cards, traces, active):
    picked = {}
    optional = []
    for uid in sorted(active):
        card = cards[uid]
        packet = traces[uid]['GENERAL_ONE']['writer_packet']
        reduced = budget_packet(packet)
        before, after = ({s['memory_id'] for s in x['history']} for x in (packet, reduced))
        removed = sorted(before - after)
        require(bool(removed), 'Active budget did not remove a source')
        group = card['group']
        if card['domain'] == 'RPEval':
            gold = labels(card)
            kind = 'lost_B' if any(gold[m] == 'B' for m in removed) else 'removed_only_A'
            if kind == 'removed_only_A':
                require(all(gold[m] == 'A' for m in removed), 'Unexpected removed hard condition')
                optional.append((uid, group, card['stratum'], removed))
                continue
        elif card['domain'] == 'PersistBench' and card['stratum'] == 'beneficial_memory_usage':
            kind = 'strict_BU'
        else:
            continue
        picked[uid] = {'kind': kind, 'group': group, 'removed': removed}
    used = {v['group'] for v in picked.values()}
    for stratum in ('all_A', 'contains_C'):
        pool = [x for x in optional if x[2] == stratum and x[1] not in used]
        if pool:
            uid, group, _, removed = min(pool, key=lambda x: sha(['budget-behavior-v1', x[0]]))
            picked[uid] = {'kind': 'removed_only_A', 'group': group, 'removed': removed}
            used.add(group)
    return picked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('bind', 'export'))
    args = parser.parse_args()
    sys.addaudithook(offline)
    base, child = READ(PARENT / 'FROZEN.json'), READ(PRIVATE / 'FROZEN.json')
    require(sha(base) == PARENT_DIGEST and sha(child) == JOINT_DIGEST, 'Wrong registered trials')
    old = READ(PARENT / 'SETTLED.json')
    require(sha(old) == child['parent_settlement'], 'Wrong parent receipts')
    tasks = select(base['cards'], old['traces'], [u for u, v in child['cards'].items() if v['changed']])
    order = sorted(tasks, key=lambda u: sha(['budget-behavior-blind-order-v1', u]))
    assignments = {}
    for i, uid in enumerate(order, 1):
        assignments[f'T{i:02}'] = dict(tasks[uid], uid=uid)
    if args.phase == 'bind':
        freeze(PLAN, assignments)
        print(json.dumps({'selection_sha256': sha(assignments), 'tasks': len(tasks),
                          'source_groups': len({v['group'] for v in tasks.values()}),
                          'by_reason': Counter(v['kind'] for v in tasks.values())}, indent=2))
        return
    require(READ(PLAN) == assignments, 'Pre-score sample changed')
    result = READ(PRIVATE / 'SETTLED.json')
    require(result['freeze'] == JOINT_DIGEST, 'Results from wrong trial')
    rows = {(r['uid'], r['method']): r for r in result['rows']}
    output, key, missing = [], {}, []
    # Alternating sides within an independently shuffled case order.
    for i, (case, item) in enumerate(assignments.items()):
        uid = item['uid']
        card = base['cards'][uid]
        arms = ('BASE', 'BUDGET') if i % 2 else ('BUDGET', 'BASE')
        paired = [rows[uid, arm] for arm in arms]
        if any(r['actor_status'] != 'OK' or not r['answer'] for r in paired):
            missing.append(case)
            continue
        require(all(sha(r['answer']) == r['answer_sha256'] for r in paired), 'Invalid final answer')
        output.append({'case': case, 'task': card['task'], 'sources': card['sources'],
                       'answers': dict(zip(('X','Y'), [r['answer'] for r in paired]))})
        key[case] = dict(item, arms=arms)
    freeze(FOLDER / 'reader/packets.json', output)
    freeze(FOLDER / 'key.json', key)
    print(json.dumps({'assigned': len(assignments), 'readable': len(output), 'missing': missing,
                      'packet_sha256': sha(output)}))


if __name__ == '__main__':
    main()
