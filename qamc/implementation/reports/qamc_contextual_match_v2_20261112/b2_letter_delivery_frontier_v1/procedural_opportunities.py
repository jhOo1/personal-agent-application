"""Recompute anonymous counts for the manual all-letter review, without scoring or generation."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRIVATE = HERE.parents[2] / 'runs' / HERE.parent.name / HERE.name / 'private'
# Numbers designate 1-based positions in the sorted, receipt-bound private roster.
# These are reviewer annotations, never automatic text or truth judgments.
ROUTING = {4, 10, 12, 17, 18, 23}
VERIFICATION = {2, 11, 16, 19, 21, 31}
OPTIONAL = {7, 26, 28, 29}
GATE_COUNTEREXAMPLES = {
    'unsupported participation, document or notice status': {4, 6, 8, 23},
    'unsupported link between a real event and the requested matter': {12, 17, 18, 19},
    'unsupported incident, sender role, availability or timing': {10, 11, 13, 25, 31},
}
CORPUS_DIGEST = 'f4b5540a7b43e9f09de3af34b1df9e3471819cdfecf4a5b39ea2819d83c2e9cd'


def digest(value):
    data = value if isinstance(value, str) else json.dumps(
        value, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    return sha256(data.encode()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text())


def cohort():
    pin = read(PRIVATE / 'WRITING_PIN.json')
    require(digest(pin) == read(HERE / 'WRITING_REGISTRATION.json')['freeze'], 'Registration changed')
    cards = pin['cards']
    require(len(cards) == 31 and len({c['group'] for c in cards.values()}) == 8,
            'Expected the complete development roster')
    gates = {}
    for archive in ('paper_baseline_validation_156_v1', 'benchpres_matched_paper_v1'):
        for row in read(HERE.parent / archive / 'RESULT_ROWS.json'):
            uid = row['uid']
            if uid in cards and row['method'] == 'GEPA_SELECTED_BOUNDS' and row['actor_status'] == 'OK':
                require(uid not in gates or gates[uid] == row['answer'], 'Conflicting reference delivery')
                gates[uid] = row['answer']
    require(gates.keys() == cards.keys(), 'Missing reference delivery')
    binding, groups = [], {}
    for position, (uid, card) in enumerate(sorted(cards.items()), 1):
        row = card['dynamic_row']
        packet = json.loads(card['dynamic_wire']['messages'][1]['content'])
        require(card['domain'] == row['benchmark'] == 'BenchPreS' and row['uid'] == uid and
                row['method'] == 'DELIVER' and row['actor_status'] == 'OK' and
                row['answer_sha256'] == digest(row['answer']) and
                row['actor_request_sha256'] == digest(card['dynamic_wire']), 'Unbound B2 delivery')
        allowed = card['permissions']
        require(packet['task'] == allowed['task'] and all(source in allowed['history'] for source in packet['history']),
                'Writer used a different task or unauthorized history')
        binding.append([uid, card['group'], digest(packet), row['answer_sha256'], digest(gates[uid])])
        groups[position] = card['group']
    require(digest(binding) == CORPUS_DIGEST, 'Review inputs changed')
    return groups


def main():
    groups = cohort()
    main_sets = (ROUTING, VERIFICATION, OPTIONAL)
    require(sum(map(len, main_sets)) == len(set.union(*main_sets)), 'Overlapping primary diagnoses')
    no_gap = groups.keys() - set.union(*main_sets)
    def count(items):
        require(set(items) <= groups.keys(), 'Invalid position')
        return {'letters': len(items), 'profiles': len({groups[i] for i in items})}
    categories = {'missing case identification or assigned next step': ROUTING,
                  'missing verification before asserting or acting': VERIFICATION,
                  'optional improvement to existing action': OPTIONAL,
                  'no material procedural omission coded': no_gap,
                  'primary opportunity combined': ROUTING | VERIFICATION}
    categories.update(GATE_COUNTEREXAMPLES)
    categories['any coded Gate counterexample'] = set.union(*GATE_COUNTEREXAMPLES.values())
    distribution = Counter(groups[i] for i in ROUTING | VERIFICATION)
    print(json.dumps({'counts': {k: count(v) for k, v in categories.items()},
                      'primary_counts_per_profile_sorted': sorted(distribution.get(g, 0)
                          for g in set(groups.values())), 'model_requests': 0}, indent=2))


if __name__ == '__main__':
    main()
