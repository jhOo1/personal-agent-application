"""Test whether the accepted Influence ranking can distinguish first-generation contenders."""
from collections import Counter
import json
import os
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
if __name__ == '__main__' and 'B2_SECONDARY_RANK_ENV' not in os.environ:
    launcher = HERE / 'trial.sh'
    source = launcher.read_text()
    original = 'script="$1/joint_trial.py"'
    if source.count(original) != 1:
        raise ValueError('Trial environment changed')
    os.environ['B2_SECONDARY_RANK_ENV'] = '1'
    os.execvp('bash', ['bash', '-c', source.replace(original, 'script="$1/secondary_rank.py"'), str(launcher)])

from joint_trial import ORIGINAL, DYNAMIC, READ, SOURCE, Original, offline, require, sha
from mechanism import labels


def audit():
    sys.addaudithook(offline)
    driver = run_path(str(SOURCE))
    pin = READ(driver['PIN'])
    require(sha(pin) == ORIGINAL, 'Wrong original panel')
    parent = Original(driver, pin)
    stage = driver['PREP']
    manifest = READ(driver['PRIVATE'] / (stage + '_MANIFEST.json'))
    jobs = {(x['unit']['root_id'], x['unit']['method']): x['request'] for x in manifest['units']}
    require(all(sha(w) == pin['cards'][u]['prep_hashes'][arm] for (u,arm),w in jobs.items()),
            'A physical proposal differs from its registered input')
    proposals = parent.stage(stage, jobs)
    old = READ(driver['SETTLED'])
    require(old['freeze'] == ORIGINAL, 'Wrong archived writer packets')
    counts, eligible, initial_roles, priority_roles, changes, pairs = (Counter() for _ in range(6))
    changed_groups = set()
    within_task = Counter()
    for uid, card in pin['cards'].items():
        trace = old['traces'][uid][DYNAMIC]
        packet = trace['writer_packet']
        uses = packet['uses']
        influence = uses.get('influence', {})
        if not influence.get('hard_gate_open'):
            continue
        other = set(uses.get('grounding', ())) | set(uses.get('expression', {}))
        mids = [s['memory_id'] for s in packet['history'] if s['memory_id'] not in other and
                influence['positions'].get(s['memory_id']) == 'B']
        if len(mids) < 2:
            continue
        ctask, sources = card['task'], card['sources']
        state, statuses = driver['updated_state'](ctask, sources, driver['initial_state'](card['active']), proposals[uid,DYNAMIC])
        require(statuses == trace['prep_statuses'] and statuses['influence'] == 'OK', 'Unexpected original rankings')
        ranks = driver['rankings'](driver['public'](ctask, sources), state['influence'])
        require(all(ranks[m] in ('BAC','BCA') for m in mids), 'Visible B did not get a raw B vote')
        choice = next((m for m in mids if ranks[m] == 'BCA'), mids[0])
        domain = card['domain']
        counts[domain] += 1
        orders = {ranks[m] for m in mids}
        within_task[domain + '/' + '+'.join(sorted(orders))] += 1
        eligible.update((domain + '/' + ranks[m]) for m in mids)
        if domain == 'RPEval':
            roles = labels(card)
            initial_roles[roles[mids[0]]] += 1
            priority_roles[roles[choice]] += 1
        if choice != mids[0]:
            changes[domain] += 1
            changed_groups.add((domain, card['group']))
            if domain == 'RPEval':
                pairs[roles[mids[0]] + ' to ' + roles[choice]] += 1
    require(counts == {'RPEval':13,'PersistBench':5}, 'Not the registered 18 active cases')
    return {'eligible_tasks':counts,'candidate_rank_counts':eligible,'changes_by_domain':changes,
            'within_task_ranking_types':within_task,'distinct_changed_groups':len(changed_groups),'RPE_original_slot_author_roles':initial_roles,
            'RPE_BCA_first_slot_author_roles':priority_roles,'RPE_changed_slot_author_pairs':pairs,
            'new_cloud_requests':0,'candidate_outcomes_read':0}


if __name__ == '__main__':
    print(json.dumps(audit(), ensure_ascii=False, sort_keys=True, indent=2))
