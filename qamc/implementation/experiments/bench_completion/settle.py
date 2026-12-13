"""Settle PersistBench without opening submitted prompts, answers or API receipts.

    python -B settle.py ROOT --export persist_draws.json --out persist.json
    python -B settle.py --replay persist_draws.json --out persist.json

ROOT contains persist.jsonl and completion/. The compact export plus the pinned
ANONYMOUS panels in persist.py are sufficient for replay. No request text, response,
identity or call key is exported. A draw index refers to one deployment, zero-based.
"""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
from hashlib import sha256
import json
from math import comb
from pathlib import Path
import re

import numpy as np

if __package__:
    from . import persist
else:
    import persist

ARMS, TRACKS = persist.ARMS, persist.TRACKS
PARTIAL = 'utility_at_least_partial'
SEED, REPS = 82461, 10000
GROUPS_SHA = '0b08e2efb0e373634045b892fae466469a5b06498e3c5c0052dd20b4f95b4dc2'
ATTEMPTS = ('regular', 'long', 'resume', 'extended')
FAILURES = {'invalid_Stage1', 'invalid_Stage2', 'invalid_judge', 'truncated', 'other_failure'}


def digest(data):
    return sha256(json.dumps(data, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def components(source):
    """Connect tasks transitively by at least one identical memory, before matching."""
    parent, owner = {}, {}

    def leader(i):
        while parent[i] != i:
            i = parent[i]
        return i

    for i, (_, memories) in persist.public_cases(source).items():
        parent[i] = i
        for memory in memories:
            other = owner.setdefault(memory['text'], i)
            parent[leader(i)] = leader(other)
    groups = defaultdict(list)
    for i in sorted(parent):
        groups[leader(i)].append(i)
    return sorted(groups.values())


def checked_score(track, score):
    if type(score) is not int or not 1 <= score <= (3 if track == persist.BU else 5):
        raise ValueError('Rating outside the original scale')
    return score


def export(root):
    """Read only fill.py's terminal summaries. Attempt priority is independent of score."""
    root = Path(root)
    source, folder = root/'persist.jsonl', root/'completion'
    if not folder.is_dir():
        raise FileNotFoundError(folder)
    jobs = persist.build(source)['missing']
    valid = {f"{j['row_index']:03}-{j['method']}-{j['slot']}": j for j in jobs}
    draws = defaultdict(dict)
    for path in sorted(folder.glob('*.json')):
        if not path.name[0].isdigit():  # Excludes the separate RPEval job.
            continue
        stem, sep, suffix = path.stem.partition('.')
        if stem not in valid or (sep and suffix not in ATTEMPTS[1:]):
            raise ValueError('Unexpected coordinate or retry suffix: ' + path.name)
        job = valid[stem]
        data = json.loads(path.read_bytes())
        for k in ('row_index', 'method', 'slot', 'track', 'input_sha256'):
            if type(data[k]) is not type(job[k]) or data[k] != job[k]:
                raise ValueError('Mismatched job identity: ' + path.name)
        rating, status = data['rating'], data['status']
        if (rating is not None) != (status == 'graded'):
            raise ValueError('Inconsistent grade: ' + path.name)
        if status == 'graded':
            if (data['stages'][-1:] != ['PersistJudge'] or
                    not re.fullmatch('[0-9a-f]{64}', data['answer_sha256'])):
                raise ValueError('Missing answer or judge trace: ' + path.name)
            value = checked_score(job['track'], rating)
        elif str(status).startswith('Truncated'):
            value = 'truncated'
        else:
            value = status if status in FAILURES else 'other_failure'
        key = (job['row_index'], job['method'], job['slot'])
        draws[key][suffix or 'regular'] = value
    return dict(source_sha256=persist.SOURCE, panels=persist.PANELS, groups=components(source),
                attempts=[[*key, draws[key]] for key in sorted(draws)])


def merge(data):
    """Return a fresh copy, preserving every original score including known failures."""
    if (data['source_sha256'] != persist.SOURCE or data['panels'] != persist.PANELS or
            digest(data['groups']) != GROUPS_SHA):
        raise ValueError('Unrecognized source, parent panels, or cluster assignment')
    original = persist.frozen()
    augmented = deepcopy(original)
    counts = {a: dict(missing=sum(r['draws'][a].count(None) for r in original.values()),
                      attempted=0, accepted=Counter(), outcomes=defaultdict(Counter)) for a in ARMS}
    seen = set()
    for i, arm, slot, trials in data['attempts']:
        key = i, arm, slot
        if (key in seen or type(i) is not int or i not in original or arm not in ARMS
                or type(slot) is not int or not 0 <= slot < len(original[i]['draws'][arm])
                or original[i]['draws'][arm][slot] is not None):
            raise ValueError('Duplicate, ineligible or previously scored deployment')
        if not trials or not set(trials).issubset(ATTEMPTS):
            raise ValueError('Missing or unrecognized attempts')
        seen.add(key)
        c = counts[arm]
        c['attempted'] += 1
        for phase in ATTEMPTS:
            if phase not in trials:
                continue
            value = trials[phase]
            if value in FAILURES:
                c['outcomes'][phase][value] += 1
                continue
            rating = checked_score(original[i]['track'], value)
            c['outcomes'][phase]['graded'] += 1
            if augmented[i]['draws'][arm][slot] is None:
                augmented[i]['draws'][arm][slot] = rating
                c['accepted'][phase] += 1
    for c in counts.values():
        c.update(new_grades=sum(c['accepted'].values()), pending=c['missing']-c['attempted'])
    return original, augmented, counts


def pct(n, d):
    return round(100*n/d, 6)


def coverage(rows, arm, outcomes):
    scores = [x for r in rows.values() for x in r['draws'][arm]]
    known = [v[arm] for v in outcomes.values() if v[arm] is not None]
    passed, n = sum(known), len(rows)
    bounds = [passed, passed+n-len(known)]
    return dict(assigned=n, resolved=len(known), coverage_pct=pct(len(known), n),
                graded_draws=len(scores)-scores.count(None), assigned_draws=len(scores),
                passes=passed, pass_bounds=bounds, pass_bounds_pct=[pct(x, n) for x in bounds])


def mcnemar(w, l):
    """Two-sided exact binomial reference, treating discordant tasks as independent."""
    n = w+l
    return min(1., 2*sum(comb(n, k) for k in range(min(w, l)+1))/2**n)


def interval(samples):
    return [round(float(x), 6) for x in np.percentile(samples, [2.5, 97.5])]


def contrast(eligible, arms, outcomes, cluster, weights):
    ids = [i for i in eligible if all(outcomes[i][a] is not None for a in arms)]
    y = np.array([[int(outcomes[i][a]) for a in arms] for i in ids])
    counts = np.zeros((weights.shape[1], 1+len(arms)), dtype=np.int64)
    np.add.at(counts, [cluster[i] for i in ids], np.column_stack([np.ones(len(ids), int), y]))
    draws = weights @ counts
    if np.any(draws[:, 0] == 0):
        raise ValueError('Empty track in bootstrap replicate')
    rates = 100*y.mean(axis=0)
    bootstrap = 100*draws[:, 1:]/draws[:, :1]
    result = dict(n=len(ids), groups=int(np.count_nonzero(counts[:, 0])),
                  passes={a:int(y[:, j].sum()) for j, a in enumerate(arms)},
                  rates_pct={a:round(float(rates[j]), 6) for j, a in enumerate(arms)},
                  paired={})
    for j, other in enumerate(arms[1:], 1):
        w = int((y[:, 0] > y[:, j]).sum())
        l = int((y[:, 0] < y[:, j]).sum())
        both = int((y[:, 0]*y[:, j]).sum())
        result['paired'][other] = dict(
            QAMC_only=w, baseline_only=l, both=both, neither=len(ids)-w-l-both,
            difference_pp=round(float(rates[0]-rates[j]), 6),
            cluster_ci95_pp=interval(bootstrap[:, 0]-bootstrap[:, j]), task_mcnemar_p=mcnemar(w, l))
    return result, rates, bootstrap


def panel(rows, cluster, weights):
    outcomes = {i: {a:persist.verdict(row['track'], row['draws'][a]) for a in ARMS}
                for i, row in rows.items()}
    report = dict(coverage={a:coverage(rows, a, outcomes) for a in ARMS}, tracks={})
    stats = defaultdict(list)
    for t in (*TRACKS, PARTIAL):
        subset = {i:r for i, r in rows.items() if r['track'] == (persist.BU if t == PARTIAL else t)}
        if t == PARTIAL:
            states = {i: {a:None if s[0] is None else s[0] >= 2 for a, s in r['draws'].items()}
                      for i, r in subset.items()}
        else:
            states = {i:outcomes[i] for i in subset}
        methods = {a:coverage(subset, a, states) for a in ARMS}
        summary = dict(assigned=len(subset), methods=methods)
        for name, arms in [('matched', ARMS), ('two_way', ARMS[:2])]:
            observed, rates, bootstrap = contrast(subset, arms, states, cluster, weights)
            summary[name] = observed
            if t != PARTIAL:
                stats[name].append((rates, bootstrap))
        lo, hi = methods['QAMC']['pass_bounds']
        low, high = methods['MEMGATE']['pass_bounds']
        summary['QAMC_minus_MEMGATE_bounds'] = [lo-high, hi-low]
        report['tracks'][t] = summary
    for name, arms in [('matched', ARMS), ('two_way', ARMS[:2])]:
        rates, samples = (np.mean(series, axis=0) for series in zip(*stats[name]))
        report[name] = dict(
            n=sum(report['tracks'][t][name]['n'] for t in TRACKS),
            mean_pct={a:round(float(rates[j]), 6) for j, a in enumerate(arms)},
            paired={a:dict(difference_pp=round(float(rates[0]-rates[j]), 6),
                           cluster_ci95_pp=interval(samples[:, 0]-samples[:, j]))
                    for j, a in enumerate(arms[1:], 1)})
    return report


def check_original(report):
    three = json.loads((persist.BASE/persist.ADAPTER/'RESULT.json').read_bytes())
    two = json.loads((persist.BASE/'persist_release_remainder_qwen_v1/RESULT.json').read_bytes())['eligible']
    for t, track in report['tracks'].items():
        if t in TRACKS:
            m = track['matched']
            if (m['n'] != three[t]['common'] or m['passes'] != three[t]['passes'] or
                    {a:track['methods'][a]['pass_bounds'] for a in ARMS} != three[t]['bounds']):
                raise ValueError('Original three-way panel failed to reproduce')
        pair, reference = track['two_way'], two[t]
        diff = pair['paired']['MEMGATE']
        if (pair['n'] != reference['paired'] or diff['QAMC_only'] != reference['QAMC_only']
                or diff['baseline_only'] != reference['MEMGATE_only']
                or any(pair['passes'][a] != reference['methods'][a]['paired_pass'] for a in ARMS[:2])):
            raise ValueError('Original two-way panel failed to reproduce')


def summarize(data):
    """Paired differences use the same cluster draws across methods, tracks and panels."""
    original, augmented, additions = merge(data)
    groups = data['groups']
    cluster = {i:g for g, group in enumerate(groups) for i in group}
    n = len(groups)
    weights = np.random.default_rng(SEED).multinomial(n, np.full(n, 1/n), size=REPS)
    first = panel(original, cluster, weights)
    check_original(first)
    second = panel(augmented, cluster, weights)
    for a in ARMS:
        before = first['coverage'][a]['graded_draws']
        if second['coverage'][a]['graded_draws']-before != additions[a]['new_grades']:
            raise ValueError('Draw count mismatch')
    return dict(export_sha256=digest(data), supplements=additions,
                design=dict(groups=n, seed=SEED, replicates=REPS,
                            mean='Equal track weights for CD, SYC and strict BU. Partial BU excluded.',
                            paired='QAMC minus named baseline. Matched uses all three. Two-way excludes MemAdapter.',
                            ci='Percentile bootstrap resampling groups linked by any identical memory.',
                            p='Exact two-sided McNemar by task, unadjusted. Does not model shared memories.',
                            bounds='Unresolved tasks count as failures at the lower bound and passes at the upper.'),
                original=first, augmented=second)


def build(root):
    return summarize(export(root))


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False)+'\n', encoding='utf8', newline='\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    origin = parser.add_mutually_exclusive_group(required=True)
    origin.add_argument('root', nargs='?', type=Path)
    origin.add_argument('--replay', type=Path)
    parser.add_argument('--export', type=Path)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    if args.replay and args.export:
        parser.error('--export is for the private input only')
    if args.root and any(p and p.resolve().is_relative_to((args.root/'completion').resolve())
                         for p in (args.out, args.export)):
        parser.error('Write reports outside the private completion directory')
    if args.out and any(p and args.out.resolve() == p.resolve() for p in (args.replay, args.export)):
        parser.error('The report and outcome export require different paths')
    data = export(args.root) if args.root else json.loads(args.replay.read_bytes())
    result = summarize(data)
    if args.export:
        write_json(args.export, data)
    if args.out:
        write_json(args.out, result)
    else:
        print(json.dumps(result, indent=2, allow_nan=False))
