"""Replay admission and projection rules offline on the 24 paired questions.

Run python -B rule_sensitivity.py ARCHIVE ORIGINAL in the frozen execution
environment with a populated tokenizer cache. --emit prints anonymous data.
By default check rule_sensitivity.json and print only aggregate counts.

The two profiles of each question use the order in ratings.json. Request IDs
extend advice_inputs.json locally. IDs below original_requests refer to recorded
inputs. Higher IDs denote reconstructed inputs without a first-batch identity.
No alternate writer is run. Input equality says nothing about a fresh draw.

compiled is the recorded policy. no_count and no_limit independently disable
dietary count removal and explicit exclusion restoration. neither disables
both. unrestricted keeps the proposed packet. prior_only projects it using
the prior ranking on both sides of the intersection, preserving linked uses.
The latter differs from the original Prior Drive arm that supplied no uses.
The reader calls, question-only plan and final writer are fixed. Role counts
follow [Ignore, Support, Drive] and summarize only projection-eligible packets.
"""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

from verify_inputs import Cache, _guard, canonical, compare_packet, load, normalized

HERE = Path(__file__).resolve().parent
MODES = ('compiled', 'no_count', 'no_limit', 'neither', 'unrestricted', 'prior_only')


def replay(row, cache, mode):
    """Intercept the terminal request. All pre-writer calls are receipt lookups."""
    from collect import ev

    diet = ev.task_dispatch.diet
    policy = ev.exclusion_policy
    count = diet['count_control']
    limit = policy.explicit_limit
    project = policy.exclusion_writer
    trace = Counter()

    def count_control(*args):
        removed = count(*args)
        trace['count_calls'] += 1
        trace['count_removed'] += len(removed)
        return [] if mode in ('no_count', 'neither') else removed

    def explicit_limit(text):
        restore = limit(text)
        trace['limit_checks'] += 1
        trace['limit_restored'] += int(restore)
        return False if mode in ('no_limit', 'neither') else restore

    def exclusion_writer(wire, prior, query):
        history = json.loads(wire['messages'][1]['content'])['history']
        ids = [s['memory_id'] for s in history]
        p = {i for i in ids if prior[i].startswith('C')}
        q = {i for i in ids if query[i].startswith('C')}
        assert len(ids) > 1 and p and not trace['eligible']
        trace.update(eligible=1, prior_drive=len(p), query_drive=len(q), joint_drive=len(p & q))
        if mode == 'unrestricted':
            return wire
        if mode == 'prior_only':
            return policy.narrow_writer(wire, prior, prior)
        return project(wire, prior, query)

    with patch.dict(diet, count_control=count_control), \
            patch.object(policy, 'explicit_limit', explicit_limit), \
            patch.object(policy, 'exclusion_writer', exclusion_writer):
        route, text, packet = ev.terminal(row, cache, True)
    assert text is None and packet is not None
    return route, packet, trace


def question(rows, cache, known):
    import collect
    from collect import ev

    task = ev.public(rows[0])[0]
    plan = ev.task_plan(rows[0], cache)
    assert plan and task == ev.public(rows[1])[0]
    ids, static = {}, set()

    def identify(packet, observed=False):
        args = normalized(ev.controlled(task, plan, packet))
        if observed:
            assert cache.read(args)['answer']
        static.add(compare_packet(args)[1])
        value = canonical(args)
        return ids.setdefault(value, len(ids))

    # Register every original arm on both sides before allocating new IDs.
    original = []
    for row, recorded in zip(rows, known['profiles'], strict=True):
        route, arms = collect.packets(row, cache)
        for arm in collect.NAMES:
            packet = arms[arm]
            index = identify(packet, True) if packet is not None else None
            assert recorded['request'][arm] == index
        original.append((route, arms['compiled']))
    n = len(ids)
    profiles = []
    for row, (route, packet) in zip(rows, original, strict=True):
        request, history, traces = {}, {}, {}
        for mode in MODES:
            action, result, trace = replay(row, cache, mode)
            assert action == route
            if mode == 'compiled':
                assert result == packet
            request[mode] = identify(result)
            history[mode] = [s['memory_id'] for s in result[0]]
            traces[mode] = trace
        base = traces['compiled']
        assert all(tr['eligible'] == base['eligible'] for tr in traces.values())
        assert all(tr[k] == base[k] for tr in traces.values()
                   for k in ('prior_drive', 'query_drive', 'joint_drive'))
        item = dict(request=request, count_calls=base['count_calls'],
                    count_removed=base['count_removed'], limit_checks=base['limit_checks'],
                    limit_restored=base['limit_restored'])
        if base['eligible']:
            prior = history['unrestricted']

            def roles(indices):
                return [sum(row['roles'][int(k[1:])] == role for k in indices) for role in 'ABC']

            item['projection'] = {key: base[key] for key in ('prior_drive', 'query_drive', 'joint_drive')}
            for mode in ('compiled', 'prior_only'):
                kept = history[mode]
                assert kept == [x for x in prior if x in kept] and kept
                assert (len(kept) < len(prior)) == (request[mode] != request['unrestricted'])
                item['projection'][mode] = dict(kept=roles(kept), removed=roles(set(prior) - set(kept)))
        else:
            assert request['compiled'] == request['prior_only'] == request['unrestricted']
        profiles.append(item)
    assert len(static) == 1
    return dict(original_requests=n, profiles=profiles)


def summarize(questions):
    entries = [(i, p, q['original_requests']) for i, q in enumerate(questions) for p in q['profiles']]
    eligible = [p['projection'] for _, p, _ in entries if 'projection' in p]

    def changes(a, b):
        changed = [i for i, p, _ in entries if p['request'][a] != p['request'][b]]
        return dict(profiles=len(changed), questions=len(set(changed)))

    out = dict(questions=len(questions), profiles=len(entries), eligible=len(eligible),
               original_requests=sum(q['original_requests'] for q in questions),
               original_matches={m: sum(p['request'][m] < n for _, p, n in entries) for m in MODES},
               changed_vs_compiled={m: changes(m, 'compiled') for m in MODES[1:]},
               empty_intersection=sum(not p['joint_drive'] for p in eligible),
               query_no_drive=sum(not p['query_drive'] for p in eligible))
    for k in ('count_calls', 'count_removed', 'limit_checks', 'limit_restored'):
        out[k] = sum(p[k] for _, p, _ in entries)
    out['projection_overlap'] = {
        name: sum(any(p['compiled']['removed']) == actual and
                  any(p['prior_only']['removed']) == prior for p in eligible)
        for name, actual, prior in (('both', True, True), ('compiled_only', True, False),
                                    ('prior_only', False, True), ('neither', False, False))}
    out['projection_overlap']['different_when_both_narrow'] = sum(
        len({p['request'][m] for m in ('compiled', 'prior_only', 'unrestricted')}) == 3
        for _, p, _ in entries)
    for mode in ('compiled', 'prior_only'):
        narrowed = [p[mode] for p in eligible if any(p[mode]['removed'])]
        counts = changes(mode, 'unrestricted')
        assert counts['profiles'] == len(narrowed)
        for field in ('kept', 'removed'):
            counts[field] = [sum(p[field][i] for p in narrowed) for i in range(3)]
        out[mode + '_narrowed'] = counts
    return out


def verify(archive, original):
    import collect

    rows, manifest = collect.build(archive)
    assert manifest == load(HERE / 'MANIFEST.json') and len(rows) == 48
    known = load(HERE / 'advice_inputs.json')['questions']
    assert len(known) == 24
    cache = Cache(original)
    questions = [question(rows[2 * i:2 * i + 2], cache, q) for i, q in enumerate(known)]
    return dict(questions=questions, summary=summarize(questions))


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description='Check anonymous input changes with local receipts')
    cli.add_argument('archive', type=Path)
    cli.add_argument('original', type=Path)
    cli.add_argument('--emit', action='store_true')
    args = cli.parse_args()
    sys.dont_write_bytecode = True
    sys.addaudithook(_guard)
    for name in ('TEMP', 'TMP', 'TMPDIR'):
        if name in os.environ:
            directory = Path(os.environ[name]) / 'data-gym-cache'
            if directory.is_dir():
                os.environ.setdefault('TIKTOKEN_CACHE_DIR', str(directory))
    try:
        data = verify(args.archive, args.original)
        if not args.emit:
            assert data == load(HERE / 'rule_sensitivity.json')
        print(json.dumps(data if args.emit else data['summary'], separators=(',', ':')))
    except Exception as exc:
        # Keep local paths and message contents out of error reports.
        import traceback
        lines = [str(n) for frame, n in traceback.walk_tb(exc.__traceback__)
                 if frame.f_code.co_filename == __file__]
        raise SystemExit(f'Offline check failed ({type(exc).__name__}, lines {",".join(lines)})') from None
