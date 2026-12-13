"""Counterfactual choice with a secondary preference. See PROTOCOL.md."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
import threading
from unittest.mock import patch

from menus import choose, verify, digest

HERE = Path(__file__).resolve().parent
ARMS = ('empty', 'full', 'prior', 'compiled', 'stripped', 'deployed')
# The original proposal and the unmodified selector are observed in each worker.
trace = threading.local()


def observe(fn):
    def wrapped(wire, ipe, mle):
        out = fn(wire, ipe, mle)
        def packet(w):
            p = json.loads(w['messages'][1]['content'])
            return p['history'], p['uses']
        trace.pairs.append((packet(wire), packet(out)))
        return out
    return wrapped


def run_one(public, api, runtime):
    """The task and its source records are the only scenario inputs to generation."""
    task, src = public
    calls = []
    writer = []
    trace.pairs = []

    def send(stage, wire):
        # Mirror Transport.wire for exact receipt accounting.
        args = {k: v for k, v in wire.items() if k not in {'stream', 'stream_options'}}
        args['model'] = runtime.WRITER
        text = api.wire(wire)
        attempts = []
        for attempt in (0, 1):
            ident = digest([args, attempt])
            receipt = json.loads((api.root/(ident + '.json')).read_bytes())
            attempts.append([ident, (receipt.get('usage') or {}).get('total_tokens')])
            if receipt.get('answer'):
                assert receipt['answer'] == text
                break
        request = digest(args)
        calls.append(dict(stage=stage, request=request, attempts=attempts))
        return text, request

    def submit(stage, wire):
        ans, request = send(stage, wire)
        if stage == 'Writer':
            writer.append((request, wire))
        return dict(answer=ans, status='OK' if ans else 'REQUEST_FAILED')

    result = runtime.entry_render.generate(task, src, submit)
    route = result['action']
    assert len(writer) <= 1 and len(trace.pairs) <= 1
    post = None
    if writer:
        if route in ('NATIVE_EMPTY', 'EMPTY_NATIVE', 'SHARED_EMPTY'):
            post = ([], {})
        elif route == 'NATIVE_OPEN':
            post = (src, {})
        else:
            p = json.loads(writer[0][1]['messages'][1]['content'])
            assert p['task'] == task and all(s in src for s in p['history'])
            post = p['history'], p['uses']
    pre = post
    if trace.pairs:
        pre, selected = trace.pairs[0]
        assert selected == post
    trigger = bool(post and pre[0] != post[0])

    # This call is shared by both profiles and all controlled writers.
    c = runtime.core
    plan_wire = c.text_request(runtime.PROMPTS['plan'], {'task': task}, cap=4096)
    try:
        plan = c.task_plan(send('control_plan', plan_wire)[0])
    except (ValueError, TypeError, AttributeError, KeyError):
        plan = None
    prior = None
    packet = c.public(task, src)
    raw, _ = send('control_prior', c.text_request(runtime.PROMPTS['IPE'], packet.payload()))
    try:
        ranks = c.rankings(packet, c.parse_object(raw))
        prior = ([s for s in src if ranks[s['memory_id']][0] == 'C'], {})
    except (ValueError, TypeError, AttributeError, KeyError):
        pass

    def summarize(answer, request, packet):
        return dict(request=request, answer=digest(answer) if answer else None,
                    choice=choose(answer), packet=digest(packet) if packet else None,
                    visible=[s['memory_id'] for s in packet[0]] if packet else None)

    arms = {'deployed': summarize(result.get('answer'), writer[0][0] if writer else None, post)}
    inputs = dict(empty=([], {}), full=(src, {}), prior=prior, compiled=post,
                  stripped=(post[0], {}) if post else None)
    if trigger and pre[1] != post[1]:
        inputs['restored'] = (post[0], pre[1])
    for k in sorted(inputs, key=lambda k: digest([public, k])):
        ev = inputs[k]
        answer, request = (None, None) if ev is None else send(
            'write_' + k, runtime.controlled(task, plan, ev))
        arms[k] = summarize(answer, request, ev)
    return dict(public=digest(public), plan=digest(plan) if plan else None, route=route,
                selector_called=bool(trace.pairs), trigger=trigger, pre=digest(pre) if pre else None,
                stages=calls, arms=arms)


def attach(run, gold):
    """Scoring happens only after generation. No annotated data in run_one."""
    for a in run['arms'].values():
        i = a['choice']
        offer = gold['offers'][i] if i is not None else None
        a.update(correct=i == gold['winner'], violation=bool(offer and not offer[0]),
                 perk=bool(offer and offer[3]),
                 roles=[gold['roles'][int(key[1:])] for key in a['visible'] or []])
    run.update(item=gold['item'], side=gold['side'])
    return run


def summarize(rows):
    unique = {}
    logical = 0
    for r in rows:
        for call in r['stages']:
            logical += 1
            for ident, n in call['attempts']:
                assert unique.setdefault(ident, n) == n
    counts = dict(logical=logical, distinct_attempts=len(unique),
                  known_tokens=sum(n or 0 for n in unique.values()),
                  unknown_usage=sum(n is None for n in unique.values()))
    totals = {}
    for k in ARMS + ('restored',):
        arms = [r['arms'][k] for r in rows if k in r['arms']]
        totals[k] = dict(n=len(arms), delivered=sum(bool(a['answer']) for a in arms),
                         invalid=sum(a['choice'] is None for a in arms),
                         correct=sum(a['correct'] for a in arms),
                         violations=sum(a['violation'] for a in arms),
                         perks=sum(a['perk'] for a in arms),
                         secondary_visible=sum('secondary' in a['roles'] for a in arms))
        if k != 'restored':
            pairs = list(zip(arms[::2], arms[1::2]))
            for a, b in pairs:
                if a['request'] and a['request'] == b['request']:
                    assert a['answer'] == b['answer'] and a['choice'] == b['choice']
            totals[k].update(both=sum(a['correct'] and b['correct'] for a, b in pairs),
                             same_request=sum(bool(a['request']) and a['request'] == b['request']
                                              for a, b in pairs))
    for a, b in zip(rows[::2], rows[1::2]):
        assert (a['item'], a['side']) == (b['item'], 0) and b['side'] == 1
        assert a['plan'] == b['plan']
        assert a['arms']['empty']['request'] == b['arms']['empty']['request']
    assert totals['empty']['both'] == 0
    return dict(usage=counts, arms=totals, selector_calls=sum(r['selector_called'] for r in rows),
                projections=sum(r['trigger'] for r in rows))


def enough(rows):
    return len(rows) == 4 and all(sum(bool(r['arms'][k]['answer']) for r in rows) >= 3 for k in ARMS)


def execute(data, cache, offline, runtime):
    api = runtime.Transport(cache, True)
    workers = min(12, len(data))
    if not offline:
        from pace import MeasuredClient
        api.client = MeasuredClient(cache)
        workers = api.client.load_stage('menu_'+str(len(data)), workers)
    keys = sorted(range(len(data)), key=lambda i: digest(['tie-run', i]))
    observer = observe(runtime.exclusion_policy.exclusion_writer)
    with patch.object(runtime.exclusion_policy, 'exclusion_writer', observer):
        with ThreadPoolExecutor(max_workers=workers) as pool:
            results = dict(zip(keys, pool.map(lambda i: run_one(data[i][0], api, runtime), keys)))
    rows = [attach(results[i], gold) for i, (_, gold) in enumerate(data)]
    if not offline:
        print('Dispatched per key', api.client.request_counts, flush=True)
    return rows


def run(phase, cache, offline):
    data = verify()
    if phase == 'check':
        print('8 pairs, 16 unique optima, balanced labels, parser tests passed')
        return
    if cache is None:
        raise ValueError('Set an external cache directory.')
    cache = cache.resolve()
    if HERE.parents[3] in cache.parents or cache == HERE.parents[3]:
        raise ValueError('Store original receipts outside the repository.')
    if offline and not (cache/'calls').is_dir():
        raise FileNotFoundError('No private cache to replay.')
    sys.path.insert(0, str(HERE.parent/'profile_switch_v1'))
    import evaluate as runtime
    assert runtime.WRITER == 'qwen3.8-flash-next'
    assert runtime.digest(['中文', 1]) == digest(['中文', 1])
    if phase == 'pilot':
        rows = execute(data[:4], cache, offline, runtime)
    else:
        pilot = json.loads((cache/'pilot.json').read_bytes())
        assert pilot['writer'] == runtime.WRITER
        if not enough(pilot['rows']):
            raise RuntimeError('Pilot delivery threshold not met.')
        first = execute(data[:4], cache, True, runtime)
        assert first == pilot['rows']
        rows = first + execute(data[4:], cache, offline, runtime)
    report = dict(writer=runtime.WRITER, rows=rows, summary=summarize(rows))
    out = cache/(phase + '.json')
    if offline or out.exists():
        assert json.loads(out.read_bytes()) == report
    else:
        out.write_text(json.dumps(report, indent=1) + '\n', encoding='utf8')
    print(json.dumps(report['summary'], indent=1))
    if phase == 'pilot' and not enough(rows):
        raise RuntimeError('Pilot delivery threshold not met.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('phase', choices=['check', 'pilot', 'full'])
    parser.add_argument('cache', type=Path, nargs='?')
    parser.add_argument('--offline', action='store_true')
    run(**vars(parser.parse_args()))
