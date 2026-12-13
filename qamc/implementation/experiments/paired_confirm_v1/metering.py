"""Read-only generation meter. Run python -B metering.py ARCHIVE PRIVATE [--json].

Requires the frozen confirm.py policy environment and cached cl100k_base data.
No transport is constructed. The writer stage must have finished. Grades are
not needed. Public output consists exclusively of aggregate counts.

physical counts the union of receipt keys. with_empty allocates one plan and
one initial Empty per question to each policy plus its own admission and both
writer slots. without_empty drops only the initial Empty writers. These are
overlapping estimates of independent operation at observed token lengths.
Cached and reasoning tokens are subsets of prompt and completion usage.
Errors without usage have unknown cost. No monetary price is inferred.
"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ARMS = ('repeat', 'full', 'prior', 'records', 'compiled')
PHASES = {'Plan': 'plan', 'IPE': 'admission', 'MLE': 'admission',
          'PacketPreparation': 'admission', 'ExtensionRoute': 'admission', 'Writer': 'write'}
FIELDS = ('requests', 'attempts', 'calls', 'exhausted', 'errors', 'retries',
          'prompt_tokens', 'completion_tokens', 'total_tokens', 'cached_tokens', 'reasoning_tokens')


class Incomplete(Exception):
    pass


def read(path):
    if not path.is_file():
        raise Incomplete
    return json.loads(path.read_bytes())


def charge(records):
    """One transport cache key, including up to two journaled attempts."""
    assert len(records) in (1, 2) and not any(r.get('answer') for r in records[:-1])
    usage = Counter(requests=1, attempts=len(records), retries=len(records)-1)
    for record in records:
        if not record.get('answer'):
            assert record.get('error') and not record.get('usage')
            usage['errors'] += 1
            continue
        u = record['usage']
        prompt, completion = u['prompt_tokens'], u['completion_tokens']
        cached = u['prompt_tokens_details']['cached_tokens']
        reasoning = u['completion_tokens_details']['reasoning_tokens']
        assert all(type(x) is int for x in (prompt, completion, cached, reasoning))
        assert prompt + completion == u['total_tokens']
        assert 0 <= cached <= prompt and 0 <= reasoning <= completion
        usage.update(calls=1, prompt_tokens=prompt, completion_tokens=completion,
                     total_tokens=u['total_tokens'], cached_tokens=cached, reasoning_tokens=reasoning)
    usage['exhausted'] = 1 - usage['calls']
    return usage


class Ledger:
    def __init__(self, folder, ev):
        self.folder, self.ev = folder, ev
        self.data = {}
        self.trace = []
        self.stage = 'Plan'

    def wire(self, wire, draw=None):
        ev = self.ev
        args = {k: v for k, v in wire.items() if k not in ('stream', 'stream_options')}
        args['model'] = ev.WRITER
        assert (draw is not None) == (self.stage == 'Writer')
        scope = 'draw-' + ev.digest(draw) if draw is not None else ''
        key = scope, ev.digest(args)
        if key not in self.data:
            folder = self.folder / scope / 'calls'
            records = []
            for attempt in (0, 1):
                path = folder / (ev.digest([args, attempt]) + '.json')
                if records and records[-1].get('answer'):
                    assert not path.exists()
                    break
                records.append(read(path))
            self.data[key] = self.stage, charge(records), records[-1].get('answer')
        stage, _, answer = self.data[key]
        assert stage == self.stage
        self.trace.append(key)
        return answer

    def admission(self, confirm, row):
        """Separate Prior's unconditional read from actual frozen admission stages."""
        original = self.ev.entry_render.generate
        status = []

        def capture(task, sources, request):
            def submit(stage, wire):
                self.stage = 'Plan' if stage == 'ExtensionPlan' else stage
                assert self.stage in PHASES
                # packets() intercepts this writer before transport.
                return request(stage, wire)
            result = original(task, sources, submit)
            status.append(result['status'])
            return result

        self.stage, self.trace = 'IPE', []
        with patch.object(self.ev.entry_render, 'generate', capture):
            route, packets = confirm.packets(row, self)
        reader, *admission = self.trace
        assert self.data[reader][0] == 'IPE' and len(status) == 1
        assert (packets['compiled'] is None) == (packets['records'] is None)
        return (route, packets), reader, admission, status[0]


def summary(data, keys):
    """Count each request once within the selected policies and draw namespaces."""
    totals = Counter()
    stages = Counter()
    for key in set(keys):
        stage, usage, _ = data[key]
        stages[stage] += usage['requests']
        totals.update(usage)
    return dict(**{k: totals[k] for k in FIELDS}, stages=dict(sorted(stages.items())))


def reconcile(data, events):
    """Match successful token multisets and count service retries, by phase.

    Timing records have no request ID. Service-internal retries are therefore
    attributed to a phase only, never assigned speculatively to an arm.
    """
    result = {}
    for phase in ('plan', 'admission', 'write'):
        keys = [key for key, (stage, _, _) in data.items() if PHASES[stage] == phase]
        usage = summary(data, keys)
        timed = [e for e in events if e['stage'] == phase]
        ok = [e for e in timed if e['ok']]
        assert Counter(e['tokens'] for e in ok) == Counter(
            data[k][1]['total_tokens'] for k in keys if data[k][1]['calls'])
        assert sum(e['retry'] == 0 for e in timed) == usage['attempts']
        assert len(ok) == usage['calls']
        usage.update(http_attempts=len(timed), http_errors=len(timed)-len(ok),
                     internal_retries=sum(e['retry'] > 0 for e in timed))
        result[phase] = usage
    return result


def allocation(data, plan, readers, upstream, writers):
    """Construct each pair's menu, then share identical requests across menus."""
    baseline, groups = set(), {a: set() for a in ARMS}
    missing = Counter()
    for q, common in plan.items():
        first = writers[q, 'empty', 0]
        assert first is not None and data[common][0] == 'Plan'
        base = {common, first}
        baseline.update(base)
        for arm in ARMS:
            keys = set(base)
            for side in (0, 1):
                i = q * 2 + side
                if arm == 'prior':
                    keys.add(readers[i])
                elif arm in ('compiled', 'records'):
                    keys.update(upstream[i])
                key = writers[q, arm, side]
                if key is None:
                    missing[arm] += 1
                else:
                    assert data[key][0] == 'Writer'
                    keys.add(key)
            if arm in ('repeat', 'full'):
                assert len(keys) == 4
            groups[arm].update(keys)
    # Distinct cache scopes for baseline, left and right, even at equal input.
    assert len(baseline) == 2 * len(plan)
    assert groups['repeat'] & groups['full'] == baseline
    assert len(groups['repeat']) == len(groups['full']) == 4 * len(plan)
    assert set.union(*groups.values()) == set(data)
    return baseline, groups, dict(sorted(missing.items()))


def report(data, plan, readers, upstream, writers, events):
    baseline, groups, missing = allocation(data, plan, readers, upstream, writers)
    phases = reconcile(data, events)
    actual = summary(data, data)
    for field in ('http_attempts', 'http_errors', 'internal_retries'):
        actual[field] = sum(r[field] for r in phases.values())
    base_writers = baseline.difference(plan.values())
    return dict(physical=actual, phases=phases, baseline=summary(data, baseline),
                with_empty={a: summary(data, keys) for a, keys in groups.items()},
                without_empty={a: summary(data, keys-base_writers) for a, keys in groups.items()},
                full_repeat_union=summary(data, groups['full'] | groups['repeat']),
                unavailable_writer_slots=missing)


def build(confirm, archive, folder):
    ev = confirm.ev
    rows = confirm.checked(archive)
    expected = dict(source=confirm.SAMPLE, writer=ev.WRITER, temperature=confirm.WRITER_T,
                    rubric=confirm.RUBRIC_ID, graders=confirm.JUDGES,
                    arms=['empty', 'repeat', *confirm.ARMS])
    assert read(folder / 'registration.json') == expected
    assert set(expected['arms']) == {'empty', *ARMS} and confirm.WRITER_T == 0.7
    ledger = Ledger(folder, ev)
    plans, plan, readers, upstream, inputs = {}, {}, {}, {}, {}
    for q in range(24):
        ledger.trace = []
        plans[q] = ev.task_plan(rows[2*q], ledger)
        plan[q], = ledger.trace

    sources = Counter()
    invalid_reads = set()
    for i, row in enumerate(rows):
        inputs[i], readers[i], upstream[i], status = ledger.admission(confirm, row)
        admission_plans = [k for k in upstream[i] if ledger.data[k][0] == 'Plan']
        assert all(k == plan[i//2] for k in admission_plans)
        _, packets = inputs[i]
        if packets['prior'] is None:
            invalid_reads.add(readers[i])
            reply = ledger.data[readers[i]][2]
            sources['invalid_prior_read' if reply else 'missing_prior_reply'] += 1
        if packets['compiled'] is None:
            sources['no_compiled_or_records_writer'] += 1
            if status == 'INVALID_FULL_RANK':
                sources['invalid_full_rank'] += 1
                if readers[i] in upstream[i] and packets['prior'] is None:
                    sources['same_invalid_read_as_prior'] += 1

    wires, aliases = confirm.writer_inputs(rows, plans, inputs)
    assert 120 <= len(wires) <= 264 and set(wires) == set(aliases.values()) - {None}
    for (q, arm, side), key in aliases.items():
        if key is None:
            assert arm in ('compiled', 'records', 'prior')
            continue
        scope = 'base' if arm == 'empty' else str(side)
        assert key == (q, scope, ev.digest(wires[key]))
        assert wires[key]['temperature'] == confirm.WRITER_T
        if arm == 'repeat':
            assert wires[key] == wires[aliases[q, 'empty', 0]]
    assert len(aliases) == 24 * (1 + 2 * len(ARMS))

    ledger.stage = 'Writer'
    draws = {}
    for key, wire in wires.items():
        ledger.trace = []
        ledger.wire(wire, key)
        draws[key], = ledger.trace
    assert len(set(draws.values())) == len(wires)
    assert {p.name for p in folder.glob('draw-*')} == {key[0] for key in draws.values()}
    writers = {slot: draws.get(key) for slot, key in aliases.items()}

    events = []
    with (folder / 'timings.jsonl').open('rb') as log:
        for line in log:
            if not line.endswith(b'\n'):
                break
            event = json.loads(line)
            if event['stage'] == 'grade':
                break
            assert event['stage'] in ('plan', 'admission', 'write')
            events.append(event)
    result = report(ledger.data, plan, readers, upstream, writers, events)
    result.update(valid_plans=sum(bool(x) for x in plans.values()),
                  missing_sources=dict(sources), invalid_prior_usage=summary(ledger.data, invalid_reads),
                  writer_alias_references=sum(k is not None for k in aliases.values()) - len(wires))
    result['stage_detail'] = {s: summary(ledger.data, [k for k, v in ledger.data.items() if v[0] == s])
                              for s in PHASES}
    return result


def measure(archive, folder):
    """Standalone offline entry. The process remains read-only after invocation."""
    if not __debug__:
        raise RuntimeError
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(HERE.parent / 'paired_switch_v1'))
    from verify_inputs import _guard
    sys.addaudithook(_guard)
    for name in ('TMPDIR', 'TEMP', 'TMP'):
        if name in os.environ:
            cache = Path(os.environ[name]) / 'data-gym-cache'
            if cache.is_dir():
                os.environ.setdefault('TIKTOKEN_CACHE_DIR', str(cache))
    import confirm
    assert Path(confirm.__file__).resolve() == HERE / 'confirm.py'
    assert folder.name == 'paired_confirm_v1'
    return build(confirm, archive, folder)


def show(result):
    print('Physical generation only. Grading excluded.')
    actual = result['physical']
    print('HTTP attempts', actual['http_attempts'], 'HTTP errors', actual['http_errors'],
          'internal retries', actual['internal_retries'])
    print('Pool or stage       plan  admit  write  success  errors   prompt  completion    total')
    def row(name, usage):
        stages = usage['stages']
        columns = [sum(n for k, n in stages.items() if PHASES[k] == phase)
                   for phase in ('plan', 'admission', 'write')]
        print(f"{name:18} " + ''.join(f"{n:6}" for n in columns)
              + ''.join(f"{usage[k]:9}" for k in
                        ('calls', 'errors', 'prompt_tokens', 'completion_tokens', 'total_tokens')))
    row('Union', actual)
    for phase, usage in result['phases'].items():
        row(phase, usage)
    print('Per-policy allocations with shared baseline. Rows overlap.')
    row('Plan + Empty', result['baseline'])
    for arm, usage in result['with_empty'].items():
        row(arm + ' + Empty', usage)
    row('Full/Repeat union', result['full_repeat_union'])
    print('Valid plans', result['valid_plans'], 'writer aliases', result['writer_alias_references'])
    print('Unavailable slots', result['unavailable_writer_slots'])
    print('Overlapping causes', result['missing_sources'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--json', action='store_true', help='Include individual stages and policies without Empty')
    args = parser.parse_args()
    try:
        result = measure(args.archive, args.folder.resolve())
        if args.json:
            print(json.dumps(result, separators=(',', ':')))
        else:
            show(result)
    except Incomplete:
        raise SystemExit('Required receipt missing. Check after the writer batch finishes.') from None
    except Exception as exc:
        # Exceptions from readers may include private text or cache paths.
        import traceback
        lines = [str(n) for frame, n in traceback.walk_tb(exc.__traceback__)
                 if frame.f_code.co_filename == __file__]
        raise SystemExit(f'Offline check failed ({type(exc).__name__}, lines {",".join(lines)})') from None


if __name__ == '__main__':
    main()
