"""Offline checks of the deployed advice compiler. Run with python -X utf8 -B check.py."""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / 'reports/qamc_contextual_match_v2_20261112'


def byte_limit(name):
    """Bound input size by UTF-8 bytes. Avoid a tokenizer download for these tiny fixtures."""
    assert name == 'cl100k_base'
    return SimpleNamespace(encode=lambda text: text.encode('utf-8'))


# Only the transport length check needs the tokenizer on this path. Load the
# repository entry point and restore the process import paths after the check.
with patch.object(sys, 'path', [str(ROOT / 'src'), str(REPORTS / 'integrated_candidate_v1'), *sys.path]), \
        patch.dict(sys.modules, tiktoken=SimpleNamespace(get_encoding=byte_limit)):
    from entry_render import generate
    from exclusion_policy import exclusion_writer
    from runtime_core import LANES, public

TASK = dict(query='推荐午餐', facts=[], current_context='')
PLAN = dict(deliverable='Lunch', requirements=[], open_decisions=[], delivery_checks=[])
IDS = ('veg', 'cafe', 'allergy')  # intentionally out of lexical order
ALL = frozenset(IDS)
DRAFT = 'Example writer output.'


def records(limits):
    return [dict(memory_id=k, text='用户：' + k + (' 必须避开' if k in limits else ' 喜欢'))
            for k in IDS]


def ranking(drives):
    return {'rankings': [dict(memory_id=k, order='CAB' if k in drives else 'BAC') for k in IDS]}


def proposal(src, visible=ALL):
    """Give each visible record a use in every channel using the real response schema."""
    effects = []
    for m in public(TASK, src).payload()['memories']:
        k = m['memory_id']
        keep = k in visible
        effects.append(dict(memory_id=k, effect='SUPPORT' if keep else 'SCOPE_MISMATCH',
                            keep_span_ids=list(m['spans']) if keep else [],
                            task_anchor=TASK['query'], use_instruction='Use ' + k if keep else None))
    return dict(influence={'rankings': [dict(memory_id=k, order='CAB' if k in visible else 'ABC')
                                        for k in reversed(IDS)]},
                grounding={'context_ids': [f'M{i}' for i, k in enumerate(IDS, 1) if k in visible]},
                expression={'memory_effects': effects})


def run(src, prior, query, prepared=None):
    # Deliberately pass raw replies. Parsing, routing, proposal assembly, source
    # selection and the actual writer request all run in the production policy.
    replies = dict(IPE=prior, MLE=query, ExtensionPlan=PLAN, ExtensionRoute={'active': list(LANES)},
                   PacketPreparation=proposal(src) if prepared is None else prepared)
    calls = {}

    def reply(stage, wire):
        assert stage not in calls, stage
        calls[stage] = wire
        if stage == 'ExtensionPlan':
            assert json.loads(wire['messages'][1]['content']) == {'task': TASK}
        return dict(status='OK', answer=DRAFT if stage == 'Writer' else json.dumps(replies[stage]))

    result = generate(TASK, src, reply)
    if 'Writer' in calls:
        assert result['answer'] == DRAFT and result['status'] == 'OK'
    else:
        assert result['answer'] is None and result['status'] == 'INVALID_FULL_RANK'
    return result['action'], calls


def content(wire):
    return wire['messages'][1]['content']


def check_packet(wire, src, keep):
    packet = json.loads(content(wire))
    assert packet['task'] == TASK and packet['task_expert'] == PLAN
    assert packet['history'] == [m for m in src if m['memory_id'] in keep]
    uses = packet['uses']
    assert set(uses) == set(LANES)
    assert uses['influence']['hard_gate_open'] is True
    assert list(uses['influence']['positions'].items()) == [(k, 'C') for k in reversed(IDS) if k in keep]
    assert uses['grounding'] == [k for k in IDS if k in keep]
    assert list(uses['expression'].items()) == [(k, 'Use ' + k) for k in IDS if k in keep]


def matrix():
    # Oracle: v4.1 Eqs. selection and projection on three visible sources.
    choices = [frozenset(k for k, b in zip(IDS, bits) if b) for bits in product((0, 1), repeat=3)]
    counts = Counter()
    for prior, query, limits in product(choices, repeat=3):
        src = records(limits)
        action, calls = run(src, ranking(prior), ranking(query))
        wire = calls['Writer']
        if not prior:
            assert action == 'NATIVE_EMPTY' and list(calls) == ['IPE', 'Writer']
            assert '<Personas>' + '\n[]\n' in content(wire)
            counts['no Drive'] += 1
            continue
        assert action == 'SPECIALIST_COMPACT' and 'MLE' in calls
        joint = prior & query
        if not joint or joint == ALL:
            keep = ALL
            counts['empty joint' if not joint else 'full joint'] += 1
        else:
            keep = joint | ((prior ^ query) & limits)
            counts['restored all' if keep == ALL else 'partial rescue' if keep != joint else 'strict'] += 1
        check_packet(wire, src, keep)
        # Reapplying the same ranking maps to this fixed wire is idempotent.
        maps = [{k: 'CAB' if k in arm else 'BAC' for k in IDS} for arm in (prior, query)]
        assert exclusion_writer(wire, *maps) == wire
    print(f'{counts.total()} synthetic inputs: {dict(counts)}')


def boundaries():
    src = records(set())
    prior = ranking({'veg'})
    invalid = {'rankings': ranking(ALL)['rankings'][:-1]}  # a required ID is absent
    assert run(src, invalid, prior)[0] == 'MISSING'
    _, optional = run(src, prior, invalid)
    _, unchanged = run(src, prior, ranking(set()))
    assert optional['Writer'] == unchanged['Writer']
    check_packet(optional['Writer'], src, ALL)

    empty = proposal(src, set())
    assert run(src, prior, invalid, empty)[0] == 'MISSING'
    action, native = run(src, prior, prior, empty)
    assert action == 'NATIVE_OPEN' and 'ExtensionPlan' not in native
    assert all(m['text'] in content(native['Writer']) for m in src)
    for visible in ({'veg'}, {'cafe', 'allergy'}):
        _, calls = run(src, prior, invalid, proposal(src, visible))
        assert 'MLE' not in calls
        check_packet(calls['Writer'], src, visible)

    # An assistant-only exclusion is not a user exclusion. A withdrawn ID
    # cannot erase free text in a retained instruction mentioning the same topic.
    src[1]['text'] = '用户：想吃午餐\n助手：必须避开某咖啡馆'
    prepared = proposal(src)
    note = 'Mention the quiet cafe.'
    prepared['expression']['memory_effects'][0]['use_instruction'] = note
    _, calls = run(src, prior, ranking({'veg', 'cafe'}), prepared)
    packet = json.loads(content(calls['Writer']))
    assert packet['history'] == src[:1] and packet['uses']['expression'] == {'veg': note}
    print('Required/optional failures, native fallback, lazy refinement and free-text scope verified.')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O so that assertions remain enabled.')
    matrix()
    boundaries()
