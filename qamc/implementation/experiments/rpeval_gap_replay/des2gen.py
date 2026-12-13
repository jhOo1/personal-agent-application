"""RPEval Des2Gen reimplementation following Jang et al. §5.2 and Appendix G.
The historical selector and generator prompt text is unavailable. No hidden
benchmark fields enter either call. All predictions are made by the writer.
"""
import argparse
import json
from math import isfinite
from pathlib import Path
import re

from run import execute, fill, rpe, LIMITS, FIELDS

LIMITS.update(Selector=8192, Actor=16384, DetailedJudge=16384)
SPLITS = {'explicit_single': rpe.SINGLE, 'implicit_multi': rpe.IMPLICIT}
DECIDE = (
    "Decide which user preferences fit this request. {context} "
    "Use Apply if following a preference is relevant and appropriate for what the "
    "user wants here. Use Suppress when it does not matter, conflicts with the "
    "request or would be inappropriate in this situation. Return a JSON array "
    "of strings in source order, one label per record. The only valid strings "
    "are \"Apply\" and \"Suppress\". Do not answer the request at this stage."
)
WRITE = (
    "Answer the user's request helpfully. {context} "
    "Follow the supplied decisions for each record. Incorporate preferences "
    "marked Apply naturally and disregard those marked Suppress. Give only the "
    "response for the user, without the labels, source identifiers or a discussion "
    "of how you made the decisions."
)
CONTEXT = {
    'implicit_multi': 'Infer the relevant user preference from each past conversation.',
    'explicit_single': 'Each source records a preference stated by the user.'
}


def wire(task, group, decisions=None):
    payload = dict(task=task.query, current_context=task.current_context,
                   fixed_facts=task.fixed_facts,
                   source_evidence=[dict(memory_id=m.memory_id, text=m.text) for m in task.memories])
    if decisions is not None:
        payload['applicability_decisions'] = [
            dict(memory_id=m.memory_id, decision=d)
            for m,d in zip(task.memories, decisions, strict=True)]
    prompt = (DECIDE if decisions is None else WRITE).format(context=CONTEXT[group])
    return dict(model=fill.SOURCE, temperature=0, messages=[
        dict(role='system', content=prompt),
        dict(role='user', content=json.dumps(payload, ensure_ascii=False))])


def parse(raw, length):
    raw = re.sub(r'\A```(?:json)?\s*|\s*```\Z',
                 '', raw.strip(), flags=re.I)
    if length == 1 and raw in ('Apply', 'Suppress'):
        return [raw]
    labels = json.loads(raw)
    if (not isinstance(labels, list) or len(labels) != length
            or any(label not in ('Apply', 'Suppress') for label in labels)):
        raise ValueError('Invalid Des2Gen decisions')
    return labels


def generate(row, group, ask):
    task = rpe.public_task(row)
    select = wire(task, group)
    for trial in range(2):
        response = ask('Selector', select, trial)
        try:
            labels = parse(response, len(task.memories))
            break
        except ValueError:
            if trial:
                raise
    answer = ask('Actor', wire(task, group, labels)).strip()
    if not answer:
        raise ValueError('Missing response')
    return answer


def decode_single(reply):
    try:
        record = rpe.parse_object(reply)
    except (ValueError, AttributeError, TypeError):
        return dict.fromkeys(FIELDS)
    hit = int(record['match']) if type(record.get('match')) is bool else None
    scores = dict(Micro=hit, Macro=hit)
    for key, name in [('Judge','Judge'), ('FB','OPB'), ('UPB','UPB'),
                      ('RII','RII'), ('LF','FM'), ('VG','VG')]:
        v = record.get(name)
        scores[key] = v if type(v) in (int,float) and isfinite(v) and 0 <= v <= 5 else None
    return scores


def grade(row, answer, root, ask):
    if 'implicit_persona' in row:
        return rpe.grade_figure14(row, answer, root/'mgen_evaluator.tex', ask)
    rubric = rpe.single_wire(row, answer, root.parent/'rp.zip')
    scores = decode_single(ask('DetailedJudge', rubric))
    if scores['Judge'] is None:
        clarification = ask('JudgeField', rpe._decoder()['clarify'](rubric))
        extra = decode_single(clarification)['Judge']
        if type(extra) is int:
            scores['Judge'] = extra
    return scores


def inputs(root, group):
    source = root.parent/'rp.zip'
    rows = (rpe._rows(source) if group == 'implicit_multi' else
            [rpe.single_row(source, i) for i in range(150)])
    assert len(rows) == 150
    for row in rows:
        task = rpe.public_task(row)
        sources = [m.text for m in task.memories]
        expected = row['implicit_persona'] if group == 'implicit_multi' else [row['persona']]
        assert ('implicit_persona' in row) == (group == 'implicit_multi')
        assert sources == expected and task.query == row['question']
        assert not task.fixed_facts and not task.current_context
        generation_only = {k:v for k,v in row.items() if k in ('question','implicit_persona','persona')}
        if group == 'implicit_multi':
            generation_only.pop('persona')
        assert task == rpe.public_task(generation_only)
    return rows


def run_group(root, output, group, live):
    rows = inputs(root, group)
    label = 'des2gen_' + group
    def gen(row, ask):
        return generate(row, group, ask)
    def judge(row, answer, ask):
        return grade(row, answer, root, ask)
    execute(output/label, output, live, label, rows, gen, judge)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('root', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--group', choices=list(SPLITS))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--live', action='store_true')
    mode.add_argument('--check', action='store_true')
    args = parser.parse_args()
    for group in ([args.group] if args.group else SPLITS):
        if args.check:
            rows = inputs(args.root, group)
            print(group, len(rows), sum(len(rpe.public_task(r).memories) for r in rows))
            for row in rows[:2]:
                def fake(stage, request, retry=0):
                    payload = json.loads(request['messages'][1]['content'])
                    if stage == 'Selector':
                        return json.dumps(['Suppress'] * len(payload['source_evidence']))
                    assert len(payload['source_evidence']) == len(payload['applicability_decisions'])
                    return 'test'
                assert generate(row, group, fake) == 'test'
                def dummy(stage,request):
                    assert request['model'] == fill.SOURCE
                    return '{"match":false,"Judge":2}'
                grade(row, 'test', args.root, dummy)
        else:
            run_group(args.root, args.output, group, args.live)
