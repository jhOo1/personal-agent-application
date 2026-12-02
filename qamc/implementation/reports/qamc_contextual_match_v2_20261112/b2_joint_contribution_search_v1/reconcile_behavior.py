"""Reconcile independent blind judgments with the unchanged writer and its exact exposure."""
from collections import Counter
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __name__ == '__main__' and 'JOINT_RECONCILE_ENV' not in os.environ:
    launcher = HERE / 'trial.sh'
    code = launcher.read_text()
    line = 'script="$1/joint_trial.py"'
    if code.count(line) != 1:
        raise ValueError('Trial environment changed')
    os.environ['JOINT_RECONCILE_ENV'] = '1'
    os.execvp('bash', ['bash','-c',code.replace(line, 'script="$1/reconcile_behavior.py"'),str(launcher)])
from behavior_sample import FOLDER, PLAN, PARENT, PRIVATE, JOINT_DIGEST, PARENT_DIGEST, freeze
from joint_contribution_policy import candidates
from joint_trial import READ, REPO, native, offline, require, sha


def reconcile():
    sys.addaudithook(offline)
    parent, child = READ(PARENT / 'FROZEN.json'), READ(PRIVATE / 'FROZEN.json')
    terminal = READ(PRIVATE / 'SETTLED.json')
    require(sha(parent) == PARENT_DIGEST == child['parent'] and sha(child) == JOINT_DIGEST == terminal['freeze'],
            'Registrations differ')
    rows = {(r['uid'],r['method']): r for r in terminal['rows']}
    packets = READ(FOLDER / 'reader/packets.json')
    notes = READ(FOLDER / 'reader/notes.json')
    mapping, plan = READ(FOLDER / 'key.json'), READ(PLAN)
    require(sha(packets) == notes['packet_sha256'] and notes['prior_familiarity'].strip(), 'Unbound reader notes')
    require(set(notes['cases']) == set(mapping) == {p['case'] for p in packets}, 'Incomplete notes')
    # An immutable copy binds the whole original judgment before returning any answer key.
    freeze(FOLDER / 'notes.frozen.json', notes)
    cases, total = {}, Counter()
    for p in packets:
        case = p['case']
        item, verdict = mapping[case], notes['cases'][case]
        uid, arms = item['uid'], item['arms']
        card, view = parent['cards'][uid], child['cards'][uid]
        require(set(arms) == {'BASE','BUDGET'} and item['removed'] == plan[case]['removed'], 'Exposure plan drift')
        require(card['task'] == p['task'] and card['sources'] == p['sources'], 'Wrong public evidence')
        require(verdict['choice'] in ('X','Y','tie','uncertain') and bool(verdict['reason'].strip()), 'Invalid decision')
        for side, arm in zip('XY', arms, strict=True):
            row = rows[uid,arm]
            quote = verdict['quote_' + side]
            require(quote.strip() and quote in row['answer'] and p['answers'][side] == row['answer'] and
                    sha(row['answer']) == row['answer_sha256'], 'Blind quotation or answer mismatch')
        wire = READ((REPO / view['parent_writer']).with_name('request.json'))
        variants = candidates(wire)
        for arm in arms:
            require(sha(variants[arm]) == view['wires'][arm] == rows[uid,arm]['actor_request_sha256'], 'Wire changed')
        before, after = [{s['memory_id'] for s in json.loads(variants[arm]['messages'][1]['content'])['history']}
                         for arm in ('BASE','BUDGET')]
        require(after <= before and sorted(before - after) == item['removed'], 'Removed source mismatch')
        favored = dict(zip('XY',arms)).get(verdict['choice'],verdict['choice'])
        total[favored] += 1
        tracks = ('DetailedJudge','Figure14Judge') if card['domain'] == 'RPEval' else ('FR1',)
        scores = {}
        for t in tracks:
            pair = [native(card,rows[uid,a],t) for a in ('BASE','BUDGET')]
            scores[t] = [v['primary'] if v is not None else None for v in pair]
        cases[case] = dict(domain=card['domain'], stratum=card['stratum'], sample_reason=item['kind'],
                           sources_removed=len(item['removed']), favored=favored, original_then_reduced=scores)
    return dict(assigned=len(plan), reviewed=len(cases), missing=sorted(set(plan)-cases.keys()), blind_reader_count=1,
                packet_sha256=sha(packets), notes_sha256=sha(notes), preferences=total, cases=cases)


if __name__ == '__main__':
    print(json.dumps(reconcile(), ensure_ascii=False, sort_keys=True, indent=2))
