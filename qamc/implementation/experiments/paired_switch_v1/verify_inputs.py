"""Verify writer input identity against local receipts without accessing a service.

Run python -B verify_inputs.py ARCHIVE ORIGINAL REPEAT with the frozen policy
dependencies and a populated local tokenizer cache. The default checks the
committed advice_inputs.json. --emit prints only that anonymous object.

Each question follows ratings.json and ledger.json in order. Its two profiles
have a request mapping parallel to delivery. IDs restart at zero per question.
A null request means the writer was never reached. IDs represent the complete
transport request after writer alias substitution and removal of streaming
options. Actual message strings, the plan and the order of records matter.

Lengths count Unicode code points, or CJK unified and compatibility ideographs
for the Han measure. The token-cap check uses reported completion usage.
Without a stop reason this check alone cannot rule out an incomplete answer.
"""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
from statistics import median
import sys
import unicodedata

HERE = Path(__file__).resolve().parent
REPEATED = ('compiled', 'full')
LEDGER = ('empty', 'compiled', 'full', 'compiled2', 'full2')


def _guard(event, args):
    if event == 'open':
        flags = os.O_CREAT | os.O_WRONLY | os.O_RDWR | os.O_TRUNC
        if (args[1] and any(m in args[1] for m in 'wax+')) or (args[2] & flags):
            raise PermissionError('Read-only check')
    if event in ('os.mkdir', 'os.rmdir', 'os.remove', 'os.rename', 'os.symlink',
                 'os.link', 'os.chmod', 'subprocess.Popen', 'socket.connect',
                 'socket.sendto', 'socket.bind', 'socket.getaddrinfo', 'http.client.connect'):
        raise PermissionError('Offline check')


def load(path):
    return json.loads(path.read_bytes())


def normalized(wire):
    from collect import ev
    args = {k: v for k, v in wire.items() if k not in ('stream', 'stream_options')}
    args['model'] = ev.WRITER
    return args


class Cache:
    """Reconstruct the collection keys. No transport instance or filesystem writes."""

    def __init__(self, root):
        self.path = root / 'calls'
        assert self.path.is_dir()

    def read(self, args):
        from collect import ev
        for attempt in (0, 1):
            receipt = load(self.path / (ev.digest([args, attempt]) + '.json'))
            if receipt.get('answer'):
                return receipt
        return {}

    def wire(self, wire):
        return self.read(normalized(wire)).get('answer')


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def compare_packet(args):
    """Check both exact message identity and identity after decoding packet JSON."""
    decoded = json.loads(canonical(args))
    body = json.loads(decoded['messages'][1]['content'])
    decoded['messages'][1]['content'] = body
    full = canonical(decoded)
    del body['history'], body['uses']
    return full, canonical(decoded)


def delivered(cache, args):
    receipt = cache.read(args)
    text = receipt['answer']
    tokens = receipt['usage']['completion_tokens']
    assert isinstance(text, str) and text and type(tokens) is int
    return text, tokens >= args['max_tokens'], receipt.get('finish_reason') is not None


def lengths(values):
    def describe(xs):
        return dict(min=min(xs), median=median(xs), max=max(xs), mean=round(sum(xs) / len(xs), 2))

    def han(text):
        return sum(unicodedata.name(c, '').startswith(
            ('CJK UNIFIED IDEOGRAPH-', 'CJK COMPATIBILITY IDEOGRAPH-')) for c in text)

    return {'n': len(values), 'characters': describe([len(t) for t in values]),
            'han': describe([han(t) for t in values])}


def verify_scores(rows, answers, original, repeated):
    """Verify both public text index spaces and both parsers against the receipts."""
    import collect
    import repeat
    from leading_line import apply, recover

    raw = load(HERE / 'ratings.json')
    first = apply(raw, load(HERE / 'first_lines.json'))
    ledger = load(HERE / 'ledger.json')
    grades = {}
    for source, arms, cache in ((first, collect.NAMES, original), (ledger, LEDGER, repeated)):
        assert len(source) == 24
        for i, q in enumerate(source):
            sides = (2 * i, 2 * i + 1)
            texts = sorted({answers[k, a] for k in sides for a in arms if answers[k, a]},
                           key=collect.ev.digest)
            assert len(texts) == len(q['scores'])
            for side, k in enumerate(sides):
                for arm in arms:
                    index = q['profiles'][side]['delivery'][arm]
                    assert answers[k, arm] == (None if index is None else texts[index])
                for t, text in enumerate(texts):
                    for j, judge in enumerate(collect.JUDGES):
                        key = k, text, j
                        if key not in grades:
                            args = repeat.arguments(rows[k], text, judge)
                            reply = cache.read(args).get('answer')
                            if source is first:
                                assert collect.parse(reply) == raw[i]['scores'][t][j][side]
                            grades[key] = recover(reply)
                        assert grades[key] == q['scores'][t][j][side]


def verify(archive, original, repeated):
    import collect
    from collect import ev

    rows, manifest = collect.build(archive)
    assert manifest == load(HERE / 'MANIFEST.json') and len(rows) == 48
    old = Cache(original)
    questions, answers = [], {}
    original_calls, extra_calls = {}, {}
    for i in range(24):
        sides = (2 * i, 2 * i + 1)
        task = ev.public(rows[sides[0]])[0]
        plan = ev.task_plan(rows[sides[0]], old)
        assert plan and task == ev.public(rows[sides[1]])[0]
        ids, decoded, fixed, aliases = {}, set(), set(), set()
        profiles = []
        for k in sides:
            _, supply = collect.packets(rows[k], old)
            request = {}
            for arm in collect.NAMES:
                if supply[arm] is None:
                    assert arm == 'prior'
                    request[arm] = answers[k, arm] = None
                    continue
                args = normalized(ev.controlled(task, plan, supply[arm]))
                packet, static = compare_packet(args)
                decoded.add(packet)
                fixed.add(static)
                identity = canonical(args)
                request[arm] = ids.setdefault(identity, len(ids))
                receipt = delivered(old, args)
                assert original_calls.setdefault(identity, receipt) == receipt
                answers[k, arm] = receipt[0]
                aliases.add((request[arm], receipt[0]))
                if arm in REPEATED:
                    # A separate receipt namespace per slot must contain the same key.
                    second = Cache(repeated / f'slot-{k:02d}-{arm}')
                    extra = delivered(second, args)
                    extra_calls[k, arm] = extra
                    answers[k, arm + '2'] = extra[0]
                    request[arm + '2'] = request[arm]
            profiles.append(dict(request=request))
        assert len(fixed) == 1
        assert len(ids) == len(decoded) == len(aliases) == len({t for _, t in aliases})
        questions.append(dict(profiles=profiles))

    verify_scores(rows, answers, old, Cache(repeated))
    original_texts = [x[0] for x in original_calls.values()]
    extra_texts = [x[0] for x in extra_calls.values()]
    assert len(original_calls) == sum(len({v for p in q['profiles']
                                          for v in p['request'].values() if v is not None})
                                       for q in questions)
    assert len(extra_calls) == 96
    repeats, same = {}, Counter()
    for arm in REPEATED:
        first = [answers[k, arm] for k in range(48)]
        second = [answers[k, arm + '2'] for k in range(48)]
        repeats[arm] = dict(first=lengths(first), second=lengths(second),
                            changed=sum(a != b for a, b in zip(first, second)),
                            proper_prefix=sum(a != b and (a.startswith(b) or b.startswith(a))
                                              for a, b in zip(first, second)))
    for q in questions:
        same[sum(p['request']['compiled'] == p['request']['full'] for p in q['profiles'])] += 1
    all_calls = list(original_calls.values()) + list(extra_calls.values())
    extra_inputs = sum(len({p['request'][arm] for p in q['profiles'] for arm in REPEATED})
                       for q in questions)
    summary = dict(
        original_requests=len(original_calls), original_texts=lengths(original_texts),
        original_references=sum(bool(answers[k, a]) for k in range(48) for a in collect.NAMES),
        first_batch_request_text_bijection=True,
        profiles_with_equal_compiled_and_full=sum(n * ct for n, ct in same.items()),
        questions_by_equal_sides={str(n): same[n] for n in (0, 1, 2)},
        repeated_requests=extra_inputs, second_texts=lengths(extra_texts), repeat=repeats,
        distinct_texts_both_batches=len(set(original_texts + extra_texts)),
        completions_at_cap=sum(limit for _, limit, _ in all_calls),
        finish_reasons_present=sum(saved for _, _, saved in all_calls))
    return dict(questions=questions, summary=summary)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description='Read-only verification of local writer receipts')
    cli.add_argument('archive', type=Path)
    cli.add_argument('original', type=Path)
    cli.add_argument('repeated', type=Path)
    cli.add_argument('--emit', action='store_true', help='Print anonymous IDs and aggregate counts')
    args = cli.parse_args()
    sys.dont_write_bytecode = True
    sys.addaudithook(_guard)
    # Avoid temporary-directory probes when the tokenizer reads its existing cache.
    for name in ('TEMP', 'TMP', 'TMPDIR'):
        if name in os.environ:
            directory = Path(os.environ[name]) / 'data-gym-cache'
            if directory.is_dir():
                os.environ.setdefault('TIKTOKEN_CACHE_DIR', str(directory))
    try:
        data = verify(args.archive, args.original, args.repeated)
        if not args.emit:
            assert data == load(HERE / 'advice_inputs.json')
        print(json.dumps(data if args.emit else data['summary'], separators=(',', ':')))
    except Exception as exc:
        # Traceback details may contain private package paths or message fragments.
        import traceback
        lines = [str(n) for frame, n in traceback.walk_tb(exc.__traceback__)
                 if frame.f_code.co_filename == __file__]
        raise SystemExit(f'Offline verification failed ({type(exc).__name__}, lines {",".join(lines)})') from None
