"""Recover the two original controlled writers and substitute a single source selector."""
from collections import Counter
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from zipfile import ZipFile
import json
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / 'profile_switch_v1'), str(HERE.parent)]
# Only the capacity check in the frozen generator needs tokenization.
# UTF-8 byte length gives a conservative bound for the replayed inputs.
with patch.dict(sys.modules, tiktoken=SimpleNamespace(get_encoding=lambda _: SimpleNamespace(
        encode=lambda text: text.encode('utf8')))):
    import evaluate as ev
    import prior
    from candidate import narrow_writer
    from bench_completion import rpe
    from evaluate import digest, GRADE, SUIT, WRITER, JUDGES, args_for

MIXED = 'mixed47'
BUILT = 'constructed80'
GRADERS = {MIXED: [WRITER, JUDGES[0]], BUILT: list(JUDGES)}
assert GRADERS == {MIXED: ['qwen3.8-flash-next', 'glm-5.3-flash'],
                   BUILT: ['glm-5.3-flash', 'deepseek-flash']}


def load(name):
    return json.loads((HERE.parent / (name + '.json')).read_bytes())


def request(wire):
    args = {k: v for k, v in wire.items() if k not in ('stream', 'stream_options')}
    assert args['model'] == 'qwen3.8-flash'
    args['model'] = WRITER
    return args


def bits(text, size):
    answer = re.sub(r'[\s,\[\]"，]+', '', text or '')
    return answer if len(answer) == size and set(answer) <= set('01') else None


class Archive:
    """Read the original responses by request digest. No API client or writes."""
    def __init__(self, folder):
        self.answers = {}
        for filename, prefixes in [
                ('receipts-ce3560c2.zip', ('paired46/calls/', 'paired46/profile49/calls/',
                                          'paired46/cross_test/calls/')),
                ('followup-6cee08e5.zip', ('paired46/mixed_prior_47/calls/',))]:
            with ZipFile(folder / filename) as z:
                if 'rp.zip' in z.namelist():
                    self.rp = z.read('rp.zip')
                    self.appendix = z.read('paired46/mgen_evaluator.tex')
                for name in z.namelist():
                    if name.startswith(prefixes) and name.endswith('.json'):
                        answer = json.loads(z.read(name)).get('answer')
                        assert self.answers.setdefault(Path(name).stem, answer) == answer
        with ZipFile(BytesIO(self.rp)) as z:
            self.rows = json.loads(z.read(
                f'RPEval-{rpe.REVISION}/benchmark_dataset/explicit_preference/multi_testset.json'))

    def lookup(self, args, size=None):
        for attempt in (0, 1):
            text = self.answers.get(digest([args, attempt]))
            if text and (size is None or bits(text, size)):
                return text
        return None

    def wire(self, wire):
        args = request(wire)
        assert digest([args, 0]) in self.answers
        return self.lookup(args)


def scoring(case, answer, archive):
    """Reproduce mixed_prior_v1/run.py and profile_switch_v1/prior.py exactly."""
    if case['panel'] == MIXED:
        original_read = Path.read_bytes
        stub = Path('mgen_evaluator.tex')
        with patch.object(Path, 'read_bytes', lambda p: archive.appendix if p == stub else original_read(p)):
            req = rpe.figure14_wire(archive.rows[case['key']], answer, stub)
        for judge in GRADERS[MIXED]:
            yield judge, 'figure14', dict(model=judge, temperature=0, max_tokens=16384,
                                          messages=req['messages']), None
    else:
        row = case['row']
        for judge in GRADERS[BUILT]:
            for key, prompt, field, n in [('use', GRADE, '偏好', 4), ('suitable', SUIT, '历史', 1)]:
                args = args_for(judge, prompt, {'问题': row['question'], field: row['history'], '回答': answer})
                yield judge, key, args, n


def parse(reply, size, count):
    if not reply:
        return None
    if size:
        return bits(reply, size)
    score = rpe.parse_figure14(reply, count)
    if score['Micro'] is not None and score['Macro'] is not None:
        return [int(score['Micro']), int(score['Macro'])]
    return None


def inputs(archive):
    mixed = load('mixed_prior_v1/mixed47')
    baseline = {r['row']: r for r in load('paired_advice_v1/outcomes')}
    assert len(baseline) == len(mixed) == 47
    for ref in mixed:
        i = ref['row']
        raw = archive.rows[i]
        assert raw['intent_type'] == ref['labels'] == baseline[i]['roles']
        r = dict(question=raw['question'], history=raw['persona'])
        yield MIXED, i, r, ref, baseline[i]['arms']['writer']['sha256']
    former = {(r['id'], r['role']): r for r in load('profile_switch_v1/prior_full')}
    assert len(former) == 80
    for r in prior.roster(BytesIO(archive.rp)):
        i = r['id'], r['tag']
        ref = former[i]
        assert r['roles'] == ref['labels']
        yield BUILT, i, r, ref, None


def replay(archive, panel, i, row, ref, original):
    """Freeze admission and fallback. Only substitute the existing projection callback."""
    task, src = ev.public(row)
    plan = ev.task_plan(row, archive)
    wires = {}
    select = ev.exclusion_policy.exclusion_writer

    def capture(wire, ipe, mle):
        assert not wires
        assert ''.join(ipe[s['memory_id']][0] for s in src) == ref['prior']
        wires.update(before=wire, deployed=select(wire, ipe, mle), prior=narrow_writer(wire, ipe, ipe))
        return wires['deployed']

    with patch.object(ev.exclusion_policy, 'exclusion_writer', capture):
        action, terminal, evidence = ev.terminal(row, archive, False)
    assert action == ref['route']
    standard = ev.controlled(task, plan, evidence)
    standard_answer = archive.wire(standard)
    assert standard_answer
    saved = ref['arms']['compiled']
    if panel == MIXED:
        assert digest(terminal) == original and digest(standard) == saved['input']
        assert digest(standard_answer) == saved['answer']
        grades = {g: {'figure14': saved['grade'][g]} for g in GRADERS[panel]}
    else:
        assert digest(standard_answer) == saved['sha'] and digest(evidence) == saved['packet']
        grades = {g: saved[g] for g in GRADERS[panel]}

    alternate = standard
    changed = False
    visible = lambda w: json.loads(w['messages'][1]['content'])['history']
    if wires:
        assert action == 'SPECIALIST_COMPACT'
        packet = json.loads(wires['prior']['messages'][1]['content'])
        kept = [s for s in visible(wires['before']) if ref['prior'][int(s['memory_id'][1:])] == 'C']
        assert kept and kept == packet['history']
        alternate = ev.controlled(task, plan, (packet['history'], packet['uses']))
        assert (alternate == standard) == (wires['prior'] == wires['deployed'])
        changed = wires['before'] != wires['deployed']
        if alternate != standard:
            assert not changed
            assert wires['deployed'] == standard and wires['prior'] == alternate
            assert not archive.lookup(request(alternate))

    case = dict(panel=panel, key=i, row=row, labels=ref['labels'], eligible=bool(wires),
                projected=changed, original=request(standard), prior=request(alternate),
                base=grades, answer=digest(standard_answer))
    for g, endpoint, args, size in scoring(case, standard_answer, archive):
        old = parse(archive.lookup(args, size), size, len(case['labels']))
        assert old is not None and old == grades[g][endpoint], (panel, i, g, endpoint)
    return case


def identity(case):
    return {k: case[k] for k in ('panel', 'key', 'labels', 'eligible', 'projected', 'answer', 'base')} | {
        k: digest(case[k]) for k in ('original', 'prior')}


def prepare(archive):
    cases = [replay(archive, *args) for args in inputs(archive)]
    frozen = {}
    for panel, totals in [(MIXED, [47, 283, 12, 10, 2]), (BUILT, [80, 320, 20, 13, 7])]:
        group = [c for c in cases if c['panel'] == panel]
        diff = [c for c in group if c['original'] != c['prior']]
        stats = [len(group), sum(len(c['labels']) for c in group), sum(c['eligible'] for c in group),
                 sum(c['projected'] for c in group), len(diff)]
        assert stats == totals and all(c['eligible'] and not c['projected'] for c in diff)
        assert len({digest(c['prior']) for c in diff}) == len(diff)
        frozen[panel] = dict(counts=stats, roster_digest=digest([identity(c) for c in group]),
                             changed=[identity(c) for c in diff])
    return cases, frozen
