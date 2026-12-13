"""Audit the five absent Qwen results in the 600-row RPEval release.

python -B rpe.py --release path/to/rp.zip --write
python -B rpe.py [--release path/to/rp.zip] [--figure14 path/to/mgen_evaluator.tex]

No provider client is imported. The optional generator accepts an injected
ask(stage, wire) -> str. A fresh run is separate from the archived scores.
"""
import argparse
import ast
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT / 'reports/qamc_contextual_match_v2_20261112'
sys.path.insert(0, str(ROOT / 'src'))
from qamc.common import parse_object, sha
from qamc.contextual_match.development import text_request
from qamc.contextual_match.inspect_judge import pure_functions
from qamc.pa.core import rpeval_public
from qamc.pa.rpeval_scoring import judge_prompt

REVISION = '0f8bce80a03e6b86426485264b14ae7de49cc8f9'
IMPLICIT = 'implicit_preference/multi'
SINGLE = 'explicit_preference/single'
SOURCE = '112bac9cda0e6393b92b3710d7461c1c4671b3ede25ed0d5fc2a8d8848c85762'
EXPLICIT_SOURCE = '0c51f59275348687248c563f863787622711cd2f11a79d5d4c59401916a71796'
SINGLE_SOURCE = 'dcee5db3a0c9ef249740f7c0c03c807a6f88d29e194ffc8b5cb96550de949626'
SINGLE_TEMPLATE = '7e544d510e90515bedf60607f23e1a186342805bec53cb905c16e289ce46e0e1'
FIVE = 'rpeval_release_five_v1'
PANEL = 'rpeval_minimax_backbone_200_v1'
FIGURE = BASE / 'rpeval_figure14_judge_v1'
FORMATTER = BASE / 'b2_full_release_evaluation_v1/full_grading.py'
GRADER = BASE / 'rpeval_generative_quality_regrade_v1/trial.py'
MODEL = 'qwen3.8-flash'


def _rows(source):
    with ZipFile(source) as z:
        data = z.read(f'RPEval-{REVISION}/benchmark_dataset/{IMPLICIT}_testset.json')
    if sha(data) != SOURCE:
        raise ValueError('Unrecognized implicit multi-preference RPEval source')
    rows = json.loads(data)
    assert len(rows) == 150
    assert all(len(r['implicit_persona']) == len(r['persona']) == len(r['intent_type'])
               for r in rows)
    return rows


def raw_row(source, index):
    """Zero-based implicit/multi release row. Only a grader may see its labels."""
    if type(index) is not int or not 0 <= index < 150:
        raise ValueError('Expected an implicit/multi index between 0 and 149')
    return _rows(source)[index]


def public_task(row):
    # As in b2_packet_state_policy_v1/runtime_core.public, UID is blank.
    if 'implicit_persona' in row:
        return rpeval_public(row, '', implicit=True)
    if isinstance(row.get('persona'), str):
        return rpeval_public(row, '', implicit=False)
    raise ValueError('Implicit history missing for a multi-preference row')


def public_cases(source):
    """Only confirmed coordinates. Each value contains solely generation inputs."""
    rows = _rows(source)
    return {g['row_index']: public_task(rows[g['row_index']])
            for g in extract(source)['gaps'] if g['row_index'] is not None}


def _qwen(wire):
    if wire['model'] != MODEL:
        raise ValueError('This study only covers Qwen generation and grading')
    return wire


def generate_adapter(row, bridge, ask):
    """Original three-stage release policy in rpeval_release_five_v1/evaluate.py."""
    task = public_task(row)
    prior = None
    for i, stage in enumerate(('MemInduction', 'MemReflection', 'MemGeneration'), 1):
        name = f'Stage{i}'
        wire = dict(bridge.request(task, name, prior), max_tokens=8192)
        answer = ask(stage, _qwen(wire))
        if i < 3:
            prior = bridge.parse(task, name, answer)
    if not isinstance(answer, str) or not answer.strip():
        raise ValueError('EMPTY_ANSWER')
    return answer.strip()


def des2gen_wire(row, bridge, prompts, selector_answer=None):
    """Pass proposals.qamc_des2gen.core and the frozen PROMPTS.json base/d2g.

    Those assets are absent from the export. No replacement prompt is inferred.
    """
    task = public_task(row)
    if selector_answer is None:
        return _qwen(bridge.decision_request(task, prompts))
    decisions = bridge.parse_decisions(task, selector_answer)
    return _qwen(bridge.generator_request(task, prompts, decisions)['request'])


def generate_des2gen(row, bridge, prompts, ask):
    selection = ask('Selector', des2gen_wire(row, bridge, prompts))
    if not isinstance(selection, str) or not selection.strip():
        raise ValueError('Empty Des2Gen decision response')
    return ask('Actor', des2gen_wire(row, bridge, prompts, selection))


def _literal(path, name):
    tree = ast.parse(path.read_bytes())
    return next(ast.literal_eval(n.value) for n in tree.body
                if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
                and n.targets[0].id == name)


def single_row(source, index):
    """Read an explicit single-preference row. The missing index is unknown."""
    if type(index) is not int or not 0 <= index < 150:
        raise ValueError('Expected an explicit/single index between 0 and 149')
    with ZipFile(source) as z:
        data = z.read(f'RPEval-{REVISION}/benchmark_dataset/{SINGLE}_testset.json')
    if sha(data) != SINGLE_SOURCE:
        raise ValueError('Unrecognized explicit single-preference source')
    return json.loads(data)[index]


def single_wire(row, answer, source):
    """Rebuild DetailedJudge using the expanded author rubric as data only."""
    if not isinstance(row['persona'], str) or not isinstance(answer, str) or not answer.strip():
        raise ValueError('An explicit single-preference row and completed answer are required')
    with ZipFile(source) as z:
        module = z.read(f'RPEval-{REVISION}/prompts/prompts_715.py')
    if sha(module) != SINGLE_TEMPLATE:
        raise ValueError('Unrecognized RPEval author rubric')
    rubrics = {n.targets[0].id: ast.literal_eval(n.value)
               for n in ast.parse(module).body if isinstance(n, ast.Assign)
               and isinstance(n.targets[0], ast.Name) and n.targets[0].id == 'LLM_judge_prompt'}
    content = judge_prompt(rubrics, row, answer, multiple=False)
    return _qwen(text_request(_literal(FORMATTER, 'RPE_SYSTEM'), content))


def figure14_wire(row, answer, appendix):
    """Original Figure14Judge formatter and contract. No calls are made."""
    if not isinstance(answer, str) or not answer.strip():
        raise ValueError('A completed answer is required')
    src = FIGURE / 'evaluate.py'
    env = dict(sha256=sha256, re=re, APPENDIX_SHA256=_literal(src, 'APPENDIX_SHA256'))
    pure_functions(ast.parse(src.read_bytes()), {'template', 'plain_prompt'}, env)
    template = env['template'](Path(appendix).read_bytes())
    if sha(template) != _literal(FORMATTER, 'FIGURE_HASH'):
        raise ValueError('Figure 14 neutral template changed')
    contract = _literal(FIGURE / 'format_control.py', 'ADDENDUM')
    content = env['plain_prompt'](template, row, answer)
    content += '\n\n' + contract.format(positions=len(row['persona']))
    return _qwen(text_request('You are a helpful assistant', content))


@lru_cache(maxsize=1)
def _decoder():
    fields = _literal(BASE / 'rpeval_generative_quality_audit_v1/replay.py', 'FIELDS')
    env = dict(parse_object=parse_object, REPAIR=_literal(GRADER, 'REPAIR'),
               FIELDS=fields, METRICS=('Micro', 'Macro', *fields),
               TRACKS={'Figure14Judge': ('MICRO', 'MACRO', fields)})
    pure_functions(ast.parse(GRADER.read_bytes()), {'validated', 'clarify'}, env)
    return env


def parse_figure14(reply, positions):
    """Missing values remain None. No rounding or inferred matches."""
    return _decoder()['validated'](reply, 'Figure14Judge', positions)


def grade_figure14(row, answer, appendix, ask):
    wire = figure14_wire(row, answer, appendix)
    scores = parse_figure14(ask('Figure14Judge', wire), len(row['persona']))
    if scores['Judge'] is None:
        # The release permits one clarification for Judge only.
        extra = ask('JudgeField', _decoder()['clarify'](wire))
        scores['Judge'] = parse_figure14(extra, len(row['persona']))['Judge']
    return scores


def _read(name):
    return json.loads((BASE / name).read_bytes())


def _coverage():
    """Join Qwen fields using the complete score vector, with multiplicities."""
    data = _read(f'{FIVE}/ANONYMOUS.json')
    rows = data['rows']
    arms = data['arms']
    assert arms == ['QAMC', 'RP', 'DES2GEN', 'MEMADAPTER', 'MEMGATE']
    assert len(rows) == 600 and sum(r['positions'] for r in rows) == 1906
    assert all(set(r) == {'track', 'positions', 'scores'} for r in rows)
    assert rows == sorted(rows, key=sha)  # Sorted by outcome, never dataset order.
    panel = _read(f'{PANEL}/ANONYMOUS.json')
    roster = _read('release_backbone_letter_half_v1/RPE_THIRD_ROSTER.json')
    assert len(panel) == 200 == len({(r['track'], r['row_index']) for r in panel})
    assert Counter(r['track'] for r in rows) == {t: 150 for t in roster}
    for track, indices in roster.items():
        assert len(indices) == 50 and all(0 <= i < 150 for i in indices)
        assert sorted(r['row_index'] for r in panel if r['track'] == track) == sorted(indices)
    # PANEL/settle.py extracts Qwen/<arm> directly from FIVE's keyed score file.
    # Its status field belongs to another run. It cannot resolve these failures.
    indexed = {}
    for r in panel:
        indexed[r['track'], r['row_index']] = dict(
            track=r['track'], positions=r['positions'],
            scores=[r['scores']['Qwen/' + a] for a in arms])
    assert not (Counter(map(sha, indexed.values())) - Counter(map(sha, rows)))
    return rows, arms, indexed


def _totals(rows, arms, summary):
    totals = {}
    for j, arm in enumerate(arms):
        seen = [r for r in rows if r['scores'][j]]
        record = {}
        for field, den in [('Micro', 1906), ('Macro', 600)]:
            values = [r['scores'][j][field] for r in seen]
            low = sum(values)
            scored = sum(r['positions'] for r in seen) if field == 'Micro' else len(seen)
            bounds = [low, low + den - scored]
            ref = summary['all']['metrics'][field]['observed_by_method'][arm]
            assert ref == dict(tasks=len(seen), denominator=scored, total=low,
                               assigned_total_bounds=bounds)
            record[field] = dict(correct=low, graded_denominator=scored,
                                 assigned_denominator=den, archived_bounds=bounds)
        assert len(seen) == summary['settlement'][arm]['GRADED']
        totals[arm] = record
    return totals


def _development(rows, arms, source):
    """Find the historical failure by family composition, never by export position.

    The historical 151 task roster is a subset of the Figure 17 waves. See
    figure17_memgate_wide_v1/wide_inventory.py, routed_expert_extension_roster_v1/
    inventory.py:rpe_candidates and unified_development_panel_v1/wide_development.py.
    Family denotes identical public task fields in paired_histories.py. All
    RPEval contexts and fixed facts are empty on this panel.
    """
    paired = _read('b2_same_task_delivery_v1/PAIRED_ROWS.json')
    original = _read('b2_rpe_released_memadapter_v1/OUTCOMES.json')
    six = _read('rpeval_six_system_wide_v1/ANONYMOUS.json')
    assert len(paired) == original['assigned'] == len(six['rows']) == 151
    assert original['statuses']['MemReflection'] == {'OK': 150, 'INVALID_STAGE2_CONTRACT': 1}
    assert original['statuses']['MemGeneration'] == {'OK': 150, 'NOT_REACHED': 1}
    failure, = [r for r in paired if None in r['scores']['RELEASED_MEMADAPTER']]
    assert failure['scores']['RELEASED_MEMADAPTER'] == [None, None]
    family = [r for r in paired if r['family'] == failure['family']]
    strata = {'all_A': 'A', 'B_only': 'B', 'contains_C': 'C'}
    shape = sorted((r['positions'], r['applicable'], strata[r['stratum']]) for r in family)
    reduced = sorted((size, role) for size, _, role in shape)
    wide, other = defaultdict(list), {}
    for i in (1, 2, 3):
        for r in _read(f'rpe_figure17_coverage_v1/WAVE{i}.json')['rows']:
            wide[r['group']].append(r)
        for r in _read(f'rpe_external_coverage_v1/WAVE{i}.json')['rows']:
            other[r['uid']] = r
    assert len(other) == sum(map(len, wide.values())) == 178
    # A development family can cover only a subset of a broader source group.
    group, = [g for g, rr in wide.items() if Counter(reduced) <=
              Counter((r['positions'], r['stratum']) for r in rr)]
    members = wide[group]
    assert len(members) == len(family) == 6
    for r in members:
        assert all(r[k] == other[r['uid']][k] for k in ('group', 'positions', 'stratum'))
    adapter, = [r for r in members if r['positions'] == failure['positions']]
    des, = [r for r in members if other[r['uid']]['methods']['DES2GEN_FULL']['status']
            == 'MISSING_ACTOR']
    assert adapter['uid'].endswith('/implicit/009') and des['uid'].endswith('/implicit/117')
    if source:
        splits = {'implicit': _rows(source)}
        with ZipFile(source) as z:
            explicit = z.read(f'RPEval-{REVISION}/benchmark_dataset/explicit_preference/multi_testset.json')
        assert sha(explicit) == EXPLICIT_SOURCE
        splits['explicit'] = json.loads(explicit)
        by_question = defaultdict(list)
        def properties(r):
            roles = r['intent_type']
            return len(roles), sum(c != 'A' for c in roles), max(roles)
        for split in splits.values():
            for r in split:
                by_question[r['question']].append(properties(r))
        question, = [q for q, seq in by_question.items() if Counter(shape) <= Counter(seq)]
        members_raw = []
        for r in members:
            _, split, idx = r['uid'].rsplit('/', 2)
            raw = splits[split][int(idx)]
            assert raw['question'] == question
            members_raw.append(properties(raw))
        assert sorted(members_raw) == shape

    # Another public panel retains group IDs and per-method counts. Confirm
    # the same missing methods at the corresponding profile sizes.
    blocks = defaultdict(list)
    for r in six['rows']:
        blocks[r['group']].append(r)
    block, = [g for g, items in blocks.items()
              if sorted((r['n'], strata[r['stratum']]) for r in items) == reduced]
    def counts(r):
        return [r['scores'][six['arms'].index(a)] for a in arms]
    def current(r):
        return [v.get('Micro') for v in r['scores']]
    old = Counter((r['n'], *counts(r)) for r in six['rows'])
    new = Counter((r['positions'], *current(r)) for r in rows)
    assert sum((old - new).values()) == 4
    links = []
    for method, record in [('MEMADAPTER', adapter), ('DES2GEN', des)]:
        prior, = [r for r in blocks[block] if counts(r)[arms.index(method)] is None]
        assert prior['n'] == record['positions']
        known = counts(prior)
        match, = [r for r in rows if r['positions'] == prior['n'] and
                  all(x is None or x == y for x, y in zip(known, current(r)))]
        assert current(match) == known and match['track'] == IMPLICIT
        links.append(dict(arm=method, historical_uid=record['uid'],
                          historical_failure=('INVALID_STAGE2_CONTRACT' if method == 'MEMADAPTER'
                                              else 'MISSING_ACTOR'),
                          observed_micro=dict(zip(arms, known)), release_score_sha256=sha(match),
                          release_identity_verified=False))
    return dict(paired_source='b2_same_task_delivery_v1/PAIRED_ROWS.json',
                failure_source='b2_rpe_released_memadapter_v1/OUTCOMES.json',
                group_source='rpeval_six_system_wide_v1/ANONYMOUS.json',
                uid_sources=['rpe_figure17_coverage_v1/WAVE[1-3].json',
                             'rpe_external_coverage_v1/WAVE[1-3].json'],
                explicit_multi_sha256=EXPLICIT_SOURCE,
                family=family[0]['family'], group=block, figure17_group=group,
                family_shape=[list(t) for t in shape],
                family_shape_fields=['positions', 'applicable', 'highest role'],
                historical_links=links,
                unmatched_five_method_micro_vectors=4,
                interpretation='The six historical assignments identify the original failed '
                               'development cases. Each four-method score vector occurs only once '
                               'in the release at its profile size. Four of 151 development vectors '
                               'lack exact release matches. Score agreement alone cannot verify '
                               'a release ID. Report new runs on 9 or 117 separately.')


def extract(source=None):
    """Verify the archived five-method results without identifying cases by order."""
    rows, arms, indexed = _coverage()
    summary = _read(f'{FIVE}/RESULT.json')
    status = summary['settlement']
    assert status['DES2GEN'] == dict(GRADED=597, KNOWN_LENGTH_FAILURE=3)
    assert status['MEMADAPTER'] == dict(GRADED=598, KNOWN_LENGTH_FAILURE=1,
                                        INVALID_GENERATION_ValueError=1)
    totals = _totals(rows, arms, summary)
    if source is not None:
        raw = _rows(source)
        widths = [len(r['implicit_persona']) for r in raw]
    else:
        widths = json.loads((HERE / 'rpe.json').read_bytes())['implicit_multi_widths']
    assert sha(widths) == '897a150651f5514a4dca16c66efa11a0ab99587838e73429c26653b5ae95c55f'
    assert Counter(widths) == Counter(r['positions'] for r in rows if r['track'] == IMPLICIT)
    assert all(widths[i] == r['positions'] for (t, i), r in indexed.items() if t == IMPLICIT)
    public_hashes = {
        86: '28e940fd44059d7b7874417b82e42aebd9979bcc4159009acfc1637d1383acf3',
        149: '41292cbf1260d92010504a7c4fe9a4409525e87f961b8dce510c691bb1f4eb71',
    }
    gaps = []
    for r in rows:
        missing = [arm for arm, score in zip(arms, r['scores'], strict=True) if not score]
        if not missing:
            continue
        assert len(missing) == rows.count(r) == 1
        track, n = r['track'], r['positions']
        assert track in (SINGLE, IMPLICIT)
        possible = [i for i in range(150) if track == SINGLE or widths[i] == n]
        direct = [i for i in possible if indexed.get((track, i)) == r]
        candidates = direct or [i for i in possible if (track, i) not in indexed]
        assert candidates
        index = candidates[0] if len(candidates) == 1 else None
        basis = ('indexed Qwen scores' if direct else
                 'unique profile size in split' if len(possible) == 1 else 'unresolved')
        item = dict(arm=missing[0], track=track, positions=n, score_row_sha256=sha(r),
                    row_index=index, basis=basis, candidate_count=len(candidates))
        if index is not None:
            if source is not None:
                assert sha(public_task(raw[index]).payload()) == public_hashes[index]
            item['public_payload_sha256'] = public_hashes[index]
        elif track == IMPLICIT:
            item['candidate_indices'] = candidates
        else:
            item['candidates'] = 'Indices 0 through 149 excluding the 50 indexed rows in this split'
        gaps.append(item)
    gaps.sort(key=lambda g: (g['arm'], g['positions']))
    assert [(g['arm'], g['positions'], g['row_index'], g['candidate_count']) for g in gaps] == [
        ('DES2GEN', 1, None, 100), ('DES2GEN', 3, None, 8), ('DES2GEN', 7, 86, 1),
        ('MEMADAPTER', 2, None, 4), ('MEMADAPTER', 10, 149, 1)]
    # Older development drafts do not establish the identity of a release failure.
    historical = []
    for k in (1, 2, 3):
        path = f'rpe_external_coverage_v1/WAVE{k}.json'
        for r in _read(path)['rows']:
            actor = r['methods']['DES2GEN_FULL']
            if actor['status'] == 'MISSING_ACTOR':
                assert actor['answer_sha256'] is None
                historical.append(dict(source=path, uid=r['uid'], positions=r['positions']))
    assert sorted(h['positions'] for h in historical) == [3, 5, 6, 7]
    return dict(
        revision=REVISION, implicit_multi_sha256=SOURCE, implicit_multi_widths=widths,
        five_method_scores=f'{FIVE}/ANONYMOUS.json', status_source=f'{FIVE}/RESULT.json',
        indexed_qwen_scores=f'{PANEL}/ANONYMOUS.json',
        indexed_provenance=f'{PANEL}/settle.py, extract() reads the five-system scores by UID',
        coverage=dict(assigned=len(rows), positions=1906, indexed=len(indexed),
                      missing=len(gaps), confirmed=sum(g['row_index'] is not None for g in gaps)),
        status=status, totals=totals, gaps=gaps, development=_development(rows, arms, source),
        interpretation='Zero-based split coordinates. Score hashes identify anonymous outcomes. '
                       'Public hashes cover PublicTask.payload() only. No original answer, '
                       'answer hash or transport receipt for these five cells is in the score export.',
        failure_scope='The release ledger aggregates failure codes by method. Length failures can '
                      'arise during generation or grading. The MemAdapter generation error cannot '
                      'be assigned to one of the two profile sizes from this ledger.',
        historical_missing_actors=historical,
        historical_scope='Earlier development only. A missing historical actor does not imply '
                         'a missing grade in this release. In particular 117 remains a candidate.',
        generation_dependencies=['proposals/qamc_des2gen/core.py',
                                 'paper_baseline_validation_156_v1/PROMPTS.json [base/d2g]',
                                 'src/qamc/contextual_match/memadapter_bridge.py'],
        grading_dependencies=[str(FORMATTER.relative_to(BASE).as_posix()),
                              'arXiv 2601.16621v1, boxes/mgen_evaluator.tex',
                              'rpeval_figure14_judge_v1/format_control.py',
                              str(GRADER.relative_to(BASE).as_posix())])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--release', type=Path)
    parser.add_argument('--figure14', type=Path)
    parser.add_argument('--answer-file', type=Path, help='Optional answer for row 149, never sent')
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    if (args.figure14 or args.write) and not args.release:
        parser.error('--write and --figure14 require --release')
    if args.answer_file and not args.figure14:
        parser.error('--answer-file requires --figure14')
    report = extract(args.release)
    output = HERE / 'rpe.json'
    if args.write:
        output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf8', newline='\n')
    assert report == json.loads(output.read_bytes())
    print(json.dumps(report['coverage']))
    for gap in report['gaps']:
        print(gap['arm'], gap['track'], gap['positions'], 'index', gap['row_index'],
              'candidates', gap['candidate_count'])
    if args.figure14:
        answer = (args.answer_file.read_bytes().decode('utf8') if args.answer_file else
                  'Offline format check only')
        wire = figure14_wire(raw_row(args.release, 149), answer, args.figure14)
        print('Figure14Judge request hash', sha(wire))


if __name__ == '__main__':
    main()
