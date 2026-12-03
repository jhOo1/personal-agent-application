"""Replay frozen, scored development assignments without generation or regrading."""
from collections import Counter, defaultdict
import json

from scores_switch import HERE, ROOT, read

TRACKS = ('DetailedJudge', 'Figure14Judge')


def summarize(pairs):
    signs = Counter(tuple((x > 0) - (x < 0) for x in pair) for pair in pairs)
    return {
        'count': len(pairs),
        'sign_counts_detailed_figure14': {f'{a},{b}': n for (a, b), n in sorted(signs.items())},
        'net': [sum(pair[t] for pair in pairs) for t in range(2)],
    }


def main():
    settled = read(ROOT / HERE.name / 'private/SETTLED.json')
    assert settled['freeze'] == read(HERE / 'REGISTRATION.json')['freeze']
    compact = read(ROOT / 'b2_packet_writer_cross_v1_deployment/private/SETTLED.json')['scores']
    cards = read(ROOT / 'b2_direct_packet_v1/private/FROZEN.json')['cards']
    rows = defaultdict(dict)
    for row in settled['rows']:
        rows[row['uid']][row['arm']] = row['scores']
    output = {}
    for arm in ('ORDINARY', 'COMPACT'):
        grouped = defaultdict(list)
        all_pairs = []
        for uid, scores in rows.items():
            baseline = compact[uid]['candidate'] if arm == 'COMPACT' else scores[arm]
            delta = tuple(scores['SWITCH'][t]['matched'] - baseline[t]['matched'] for t in TRACKS)
            grouped[cards[uid]['group']].append(delta)
            all_pairs.append(delta)
        tasks = summarize(all_pairs)
        groups = [summarize(v)['net'] for v in grouped.values()]
        leave_one = [[tasks['net'][t] - g[t] for g in groups] for t in range(2)]
        output[arm] = {'tasks': tasks, 'sources': summarize(groups),
                       'omit_one_source_range': [[min(x), max(x)] for x in leave_one]}
    print(json.dumps(output, indent=2))


if __name__ == '__main__':
    main()
