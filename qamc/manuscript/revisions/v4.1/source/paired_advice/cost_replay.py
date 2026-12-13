"""Offline generation-cost accounting. The default report needs only costs.json.

Use --receipts ARCHIVE ORIGINAL REPEAT EMPTY PROFILE_ZIP for read-only replay.
No client is constructed. --emit prints anonymized grouped counts only.
"""
import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
FIELDS = ('calls', 'unmetered', 'prompt', 'completion', 'cached', 'reasoning')
POLICIES = {
    'paired': ('empty', 'full', 'prior', 'records', 'compiled'),
    'switch': ('empty', 'full', 'prior', 'compiled', 'deployed'),
    'extra': ('full', 'compiled', 'empty'),
}
STAGES = ('Plan', 'IPE', 'MLE', 'ExtensionRoute', 'PacketPreparation', 'Writer')


def read(path):
    return json.loads(path.read_bytes())


def estimate(data, study, arms=None, mode='dedup', subset=False, stage=None):
    """Return summed receipt fields for a policy or union, optionally one stage.

    profile charges every reference. question shares just the task plan.
    dedup shares all identical calls in the selected policies. Slot-specific
    repeats remain distinct. unmetered counts actual failed receipt keys once
    even in profile mode, never projected retries.
    """
    if mode not in ('profile', 'question', 'dedup'):
        raise ValueError('Invalid accounting mode or subset')
    if stage is not None and stage not in STAGES:
        raise ValueError('Invalid stage')
    labels = POLICIES[study]
    if arms is None:
        arms = labels
    elif isinstance(arms, str):
        arms = (arms,)
    indices = {labels.index(a) for a in arms}
    totals = dict.fromkeys(FIELDS, 0)
    for name, all_refs, sub_refs, *values in data[study]:
        if stage is not None and name != stage:
            continue
        vector = sub_refs if subset else all_refs
        n = sum(int(vector[i]) for i in indices)
        if not n:
            continue
        if mode == 'dedup' or (mode == 'question' and name == 'Plan'):
            n = 1
        for field, value in zip(FIELDS, values):
            totals[field] += value * (1 if field == 'unmetered' else n)
    totals['total'] = totals['prompt'] + totals['completion']
    return totals


def budgets(data, stage=None):
    """Pool costs including one common task plan and original Empty per question."""
    def original(arms):
        return estimate(data, 'paired', arms, stage=stage)

    def no_history(prefix):
        first = original('empty')
        extra = estimate(data, 'extra', 'empty', subset=prefix, stage=stage)
        return {k: first[k] + extra[k] for k in first}

    return {'Full+Empty': original(('full', 'empty')), 'E3': no_history(True),
            'Compiled+Empty': original(('compiled', 'empty')),
            'Mixed': original(None), 'Empty-matched': no_history(False)}


def verify(data):
    """Check the aggregate ledger without any prompts, network or tokenizer."""
    assert data['fields'] == list(FIELDS)
    assert data['policies'] == {s: list(v) for s, v in POLICIES.items()}
    for study, labels in POLICIES.items():
        for stage, refs, subset, *counts in data[study]:
            assert stage in STAGES and len(counts) == len(FIELDS)
            assert len(refs) == len(subset) == len(labels)
            assert all(0 <= int(b) <= int(a) <= 4 for a, b in zip(refs, subset))
            assert any(int(x) for x in refs)
            assert all(type(x) is int and x >= 0 for x in counts)
            assert counts[0] and counts[4] <= counts[2] and counts[5] <= counts[3]
    for study, n, q, reduced in (('paired', 48, 24, 47), ('switch', 80, 20, 60)):
        for arm in POLICIES[study]:
            for sub, size in ((False, n), (True, reduced)):
                writing = estimate(data, study, arm, 'profile', sub, 'Writer')
                assert writing['calls'] == size - int(study == 'paired' and arm == 'prior' and not sub)
                if arm != 'deployed':
                    assert estimate(data, study, arm, 'profile', sub, 'Plan')['calls'] == size
                    assert estimate(data, study, arm, 'dedup', sub, 'Plan')['calls'] == q
    assert estimate(data, 'paired', stage='Writer')['calls'] == 156
    assert estimate(data, 'paired')['calls'] == 351
    assert estimate(data, 'paired')['total'] == 632426
    for arm, size in zip(POLICIES['extra'], (48, 48, 132)):
        assert estimate(data, 'extra', arm, stage='Writer')['calls'] == size
    for pool in ('Full+Empty', 'E3'):
        assert budgets(data, 'Plan')[pool]['calls'] == 24
        assert budgets(data, 'Writer')[pool]['calls'] == 72
        assert budgets(data)[pool]['calls'] == 96
    assert budgets(data, 'Writer')['Empty-matched']['calls'] == 156


def meter(records):
    result = Counter()
    for r in records:
        if not r.get('answer'):
            assert 'error' in r and not r.get('usage')
            result['unmetered'] += 1
            continue
        u = r['usage']
        p, c = u['prompt_tokens'], u['completion_tokens']
        assert p + c == u['total_tokens']
        result.update(calls=1, prompt=p, completion=c,
                      cached=u['prompt_tokens_details']['cached_tokens'],
                      reasoning=u['completion_tokens_details']['reasoning_tokens'])
    assert result['calls'] == 1
    return result


class Replay:
    """Read exact transport keys, recording only live references in each path."""

    def __init__(self, ev, normalized, source):
        self.ev, self.normalized, self.source = ev, normalized, source
        self.calls = {}
        self.references = defaultdict(Counter)
        self.owners = {}
        self.stage = None
        self.trace = []

    def wire(self, wire):
        args = self.normalized(wire)
        code = self.ev.digest(args)
        if code not in self.calls:
            records = []
            for attempt in (0, 1):
                name = self.ev.digest([args, attempt]) + '.json'
                records.append(self.source(name))
                if records[-1].get('answer'):
                    break
            self.calls[code] = self.stage, meter(records), records[-1]['answer']
        stage, _, answer = self.calls[code]
        assert stage == self.stage
        self.trace.append(code)
        return answer

    def reference(self, q, arm, subset, keys):
        assert len(keys) == len(set(keys))
        for key in keys:
            assert self.owners.setdefault(key, q) == q
            self.references[key][arm, False] += 1
            if subset:
                self.references[key][arm, True] += 1

    def packed(self, study):
        assert self.references.keys() == self.calls.keys()
        groups = defaultdict(Counter)
        for key, refs in self.references.items():
            stage, usage, _ = self.calls[key]
            vectors = [''.join(str(refs[a, sub]) for a in POLICIES[study])
                       for sub in (False, True)]
            groups[(stage, *vectors)].update(usage)
        return [[*group, *(counts[f] for f in FIELDS)] for group, counts in sorted(groups.items())]

    def packets(self, collect, row, paired):
        """Trace stages without changing the payload, policy or return values."""
        original = self.ev.entry_render.generate
        writer = []

        def tracked(task, sources, request):
            def submit(stage, wire):
                self.stage = 'Plan' if stage == 'ExtensionPlan' else stage
                assert self.stage in STAGES
                if stage == 'Writer':
                    writer.append(self.ev.digest(self.normalized(wire)))
                return request(stage, wire)
            return original(task, sources, submit)

        self.stage, self.trace = 'IPE', []
        with patch.object(self.ev.entry_render, 'generate', tracked):
            route, packets = collect.packets(row, self)
            # The first read belongs to Prior. All later calls are QAMC admission.
            reader, *admission = self.trace
            assert self.calls[reader][0] == 'IPE' and len(writer) == 1
            deployed = None
            if not paired:
                # Only the older study also executed the unmodified terminal writer.
                self.trace = []
                actual, deployed, evidence = self.ev.terminal(row, self, False)
                assert actual == route and evidence == packets['compiled'] and deployed
                assert self.trace == admission + [writer[0]] and writer == [writer[0]] * 2
        return route, packets, reader, admission, writer[0], deployed


def reconcile(folder, replay, stage_names):
    """Cross-check independent successful timing multisets and unknown failures."""
    events = [json.loads(line) for line in (folder / 'timings.jsonl').read_bytes().splitlines()]
    for name, stages in stage_names.items():
        timed = [e for e in events if e['stage'] == name]
        used = [u for stage, u, _ in replay.calls.values() if stage in stages]
        assert Counter(e['tokens'] for e in timed if e['ok']) == Counter(
            u['prompt'] + u['completion'] for u in used)
        errors = [e for e in timed if not e['ok']]
        assert sum(u['unmetered'] for u in used) == len(errors)
        assert all(e['status'] == 503 and not e.get('tokens') for e in errors)


def extras(ev, normalized, repeats, empty, jobs):
    """Per-slot caches represent separate draws even when the request is identical."""
    result = []
    for folder, stage, items in ((repeats, 'additional', jobs[0]), (empty, 'write-empty', jobs[1])):
        totals = defaultdict(Counter)
        times = Counter()
        for sub, arm, wire, prefix in items:
            rep = Replay(ev, normalized, lambda name: read(folder / sub / 'calls' / name))
            rep.stage = 'Writer'
            rep.wire(wire)
            usage = rep.calls[rep.trace[0]][1]
            totals[arm, prefix].update(usage)
            times[usage['prompt'] + usage['completion']] += 1
        log = [json.loads(line) for line in (folder / 'timings.jsonl').read_bytes().splitlines()]
        timed = [e for e in log if e['stage'] == stage]
        assert all(e['ok'] for e in timed) and Counter(e['tokens'] for e in timed) == times
        for (arm, prefix), counts in sorted(totals.items()):
            vector = ''.join(str(int(arm == a)) for a in POLICIES['extra'])
            result.append(['Writer', vector, vector if prefix else '000',
                           *(counts[f] for f in FIELDS)])
    return result


def study_rows(collect, rep, rows, paired, jobs=None):
    ev = collect.ev
    if paired:
        public = read(HERE / 'advice_inputs.json')['questions']
        ratings = read(HERE / 'ratings.json')
    else:
        old = HERE.parent / 'profile_switch_v1'
        previous = read(old / 'prior_full.json')
        base = iter(read(old / 'full.json'))
    size = 2 if paired else 4
    equal = Counter()
    unobserved = set()
    for i, row in enumerate(rows):
        q, side = divmod(i, size)
        task = ev.public(row)[0]
        if not side:
            fixed, ids, texts = task, {}, {}
            rep.stage, rep.trace = 'Plan', []
            plan = ev.task_plan(row, rep)
            assert plan
            common, = rep.trace
        assert fixed == task
        route, packets, reader, admission, native, answer = rep.packets(collect, row, paired)
        assert all(k == common for k in admission if rep.calls[k][0] == 'Plan')
        upstream = [k for k in admission if k != common]
        subset = packets['prior'] is not None if paired else row['tag'] != 'D'
        assert packets['compiled'] is not None
        if not paired:
            reference = previous[i]
            assert (row['id'], row['tag'], route) == (
                reference['id'], reference['role'], reference['route'])
            rep.reference(q, 'deployed', subset, admission + [native])
            if subset:
                check = next(base)
                assert (check['id'], check['role']) == (row['id'], row['tag'])
                assert check['arms']['deployed']['sha'] == ev.digest(answer)
        for arm, packet in packets.items():
            if not paired and arm == 'records':
                continue
            pre = [reader] if arm == 'prior' else upstream if arm in ('compiled', 'records') else []
            rep.stage, rep.trace = 'Writer', []
            text = None
            if packet is not None:
                wire = ev.controlled(task, plan, packet)
                text = rep.wire(wire)
                key, = rep.trace
                if arm == 'compiled' and key == native:
                    equal['all'] += 1
                    equal['subset'] += int(subset)
                elif arm == 'compiled' and paired:
                    unobserved.add(native)
            rep.reference(q, arm, subset, [common] + pre + rep.trace)
            if paired:
                index = ids.setdefault(key, len(ids)) if text else None
                assert public[q]['profiles'][side]['request'][arm] == index
                texts[side, arm] = text
                if arm in ('compiled', 'full'):
                    assert text
                    jobs[0].append((f'slot-{i:02d}-{arm}', arm, wire, False))
                if arm == 'empty' and side == 0:
                    assert text
                    empty_wire = wire
            else:
                original = reference['arms']['raw' if arm == 'full' else arm]
                assert ev.digest(packet) == original['packet'] and ev.digest(text) == original['sha']
        if paired and side == 1:
            pool = sorted(set(texts.values()) - {None}, key=ev.digest)
            assert len(pool) == len(ids) == len(ratings[q]['scores'])
            for (j, name), value in texts.items():
                idx = ratings[q]['profiles'][j]['delivery'][name]
                assert value == (None if idx is None else pool[idx])
            assert len({texts[0, 'empty'], texts[0, 'full'], texts[1, 'full']}) == 3
            assert len(ids) >= 3
            jobs[1].extend((f'q{q:02d}-empty-{k:02d}', 'empty', empty_wire, k <= 2)
                           for k in range(1, len(ids)))
    assert unobserved.isdisjoint(rep.calls)
    return dict(equal)


def replay(archive, original, repeat, empty, profile_zip):
    # Install the same process-wide read-only and socket guard as verify_inputs
    # before importing any policy code. No live transport or cache writer.
    sys.dont_write_bytecode = True
    from verify_inputs import _guard, normalized
    sys.addaudithook(_guard)
    for var in ('TEMP', 'TMP', 'TMPDIR'):
        cache = Path(os.environ.get(var, '.')) / 'data-gym-cache'
        if cache.is_dir():
            os.environ.setdefault('TIKTOKEN_CACHE_DIR', str(cache))
    import collect
    import prior

    data = dict(fields=list(FIELDS), policies={s: list(v) for s, v in POLICIES.items()})
    rows, manifest = collect.build(archive)
    assert len(rows) == 48 and manifest == read(HERE / 'MANIFEST.json')
    paired = Replay(collect.ev, normalized, lambda name: read(original / 'calls' / name))
    jobs = ([], [])
    data['native_writer_matches'] = dict(paired=study_rows(collect, paired, rows, True, jobs))
    reconcile(original, paired, dict(plan=['Plan'], admit=STAGES[1:-1], write=['Writer']))
    data['paired'] = paired.packed('paired')
    data['extra'] = extras(collect.ev, normalized, repeat, empty, jobs)
    with ZipFile(profile_zip) as z:
        index, = [n for n in z.namelist() if n.endswith('/prior_full.json')]
        assert json.loads(z.read(index)) == read(HERE.parent / 'profile_switch_v1/prior_full.json')
        prefix = index.rsplit('/', 1)[0] + '/calls/'
        before = Replay(collect.ev, normalized, lambda name: json.loads(
            z.read(prefix + name)))
        extended = prior.roster(archive)
        assert len(extended) == 80
        data['native_writer_matches']['switch'] = study_rows(collect, before, extended, False)
        data['switch'] = before.packed('switch')
    verify(data)
    return data


def report(data):
    for study, other in (('paired', 47), ('switch', 60)):
        print(f'{study}   profile calls/tokens   plan shared   dedup   subset({other}) profile')
        for arm in (*POLICIES[study], None):
            def cell(mode, sub=False):
                x = estimate(data, study, arm, mode, sub)
                return f"{x['calls']}/{x['total']}"
            cells = [cell(m) if arm or m == 'dedup' else '' for m in ('profile', 'question', 'dedup')]
            cells.append(cell('profile', True) if arm else '')
            print(f"{arm or 'union':10}", *(f"{s:>13}" for s in cells))
    print('Additional writers only')
    for arm in POLICIES['extra']:
        x = estimate(data, 'extra', arm)
        print(f"{arm:16} {x['calls']:3} {x['total']:7}")
    print('Pools             calls  prompt  completion  total  unmetered')
    for name, x in budgets(data).items():
        print(f"{name:16}", *(f"{x[k]:7}" for k in
              ('calls', 'prompt', 'completion', 'total', 'unmetered')))
    print('Native writer input matches', data['native_writer_matches'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--receipts', type=Path, nargs=5,
                        metavar=('ARCHIVE', 'ORIGINAL', 'REPEAT', 'EMPTY', 'PROFILE_ZIP'))
    parser.add_argument('--emit', action='store_true', help='Print only the grouped ledger')
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit('Enable assertions')
    try:
        data = replay(*args.receipts) if args.receipts else read(HERE / 'costs.json')
        verify(data)
        if args.emit:
            print(json.dumps(data, separators=(',', ':')))
        else:
            if args.receipts:
                assert data == read(HERE / 'costs.json')
            report(data)
    except Exception as exc:
        # Never print a receipt, message, helper exception or private path.
        import traceback
        lines = [str(i) for frame, i in traceback.walk_tb(exc.__traceback__)
                 if frame.f_code.co_filename == __file__]
        raise SystemExit(f'Offline check failed ({type(exc).__name__}, lines {",".join(lines)})') from None


if __name__ == '__main__':
    main()
