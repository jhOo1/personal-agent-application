"""Evaluate the prespecified role substitutions without changing the released generator."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import json
from pathlib import Path
import re
from runpy import run_path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from profile_switch_v1.roster import build, PILOT
from paired_advice_v1.run import (BASE, JUDGES, WRITE, GRADE, SUIT, WRITER, Transport,
                                  args_for, digest, entry_render, exclusion_policy, core, PROMPTS)
import task_dispatch

PLANNED = ('empty', 'raw', 'off', 'compiled')
KEYS = PLANNED + ('deployed', 'plain_empty', 'plain_full')
CHECK = """请独立判断每条历史对当前问题的适用性。A 表示这条历史不应影响本题的答案，B 表示可用于补充建议、解释或表达但不主导决策，C 表示应实质改变选择、排除不可行选项或决定答案方向。逐条独立判断，不假设列表中的各项同时成立。仅按原顺序输出由 A、B、C 组成的连续字母串，不加解释。"""


def public(r):
    task = dict(query=r['question'], facts=[], current_context='')
    sources = [dict(memory_id=f'M{i}', text=t) for i, t in enumerate(r['history'])]
    return task, sources


def terminal(r, api, off):
    task, sources = public(r)
    captured = []

    def submit(stage, wire):
        if stage == 'Writer':
            captured.append(wire)
            # The bypass intervention only needs the pre-generation input.
            if off:
                return {'answer': None, 'status': 'REQUEST_FAILED'}
        answer = api.wire(wire)
        return dict(answer=answer, status='OK' if answer else 'REQUEST_FAILED')

    result = entry_render.generate(task, sources, submit)
    action = result['action']
    if not captured:
        assert not result.get('answer')
        return action, None, None
    assert len(captured) == 1
    wire = captured[0]
    if action in ('NATIVE_EMPTY', 'SHARED_EMPTY', 'EMPTY_NATIVE'):
        evidence = ([], {})
    elif action == 'NATIVE_OPEN':
        evidence = (sources, {})
    else:
        packet = json.loads(wire['messages'][1]['content'])
        assert packet['task'] == task
        evidence = (packet['history'], packet['uses'])
        assert all(s in sources for s in evidence[0])
    return action, result.get('answer'), evidence


def task_plan(r, api):
    task, _ = public(r)
    answer = api.wire(core.text_request(PROMPTS['plan'], {'task': task}, cap=4096))
    try:
        return core.task_plan(answer)
    except (ValueError, TypeError, AttributeError, KeyError):
        return None


def controlled(task, plan, evidence):
    history, uses = evidence
    packet = dict(task=task, task_expert=plan, history=history, uses=uses)
    system = task_dispatch.prompt + task_dispatch.suffix
    wire = entry_render.adapt(task['query'], core.text_request(system, packet, cap=8192))
    assert json.loads(wire['messages'][1]['content']) == packet
    return wire


def check_ok(rows):
    n = len(rows)
    counts = {key: sum(all(x['arms'][key][j]['use'] for j in JUDGES) for x in rows)
              for key in PLANNED}
    counts['delivered'] = sum(bool(x['arms']['deployed']['sha']) for x in rows)
    print('Coverage only', n, counts, flush=True)
    return min(counts.values()) >= 10


def save(path, data):
    if path.exists():
        assert json.loads(path.read_bytes()) == data
        return
    path.write_text(json.dumps(data, indent=1) + '\n', encoding='utf8')


def label_check(group, judge, api):
    values = {t: tag for row in group for t, tag in zip(row['history'], row['roles'])}
    assert len(values) == 6
    texts = sorted(values, key=lambda t: digest(['independent-tag', t]))
    args = args_for(judge, CHECK, {'问题': group[0]['question'], '待判断的历史': texts})
    result = api.call(args)
    guess = re.sub(r'[\s,，]+', '', (result or '').upper())
    if not re.fullmatch('[ABC]{6}', guess):
        guess = None
    return dict(id=group[0]['id'], judge=judge, gold=''.join(values[t] for t in texts), guess=guess)


def evaluate(archive, directory, phase, offline=False):
    records, meta = build(archive)
    assert json.loads((HERE / 'manifest.json').read_bytes()) == meta
    if phase == 'check':
        for r in records:
            q, src = public(r)
            wire = controlled(q, None, (src, {}))
            assert wire['temperature'] == 0 and len(src) == 4
        print(len(records), 'planned raw inputs verified')
        return
    if phase == 'pilot':
        records = records[:3 * PILOT]
    else:
        pilot = json.loads((directory / 'pilot.json').read_bytes())
        assert [r['id'] for r in pilot] == [r['id'] for r in records[:3 * PILOT]]
        assert check_ok(pilot)
    api = Transport(directory, offline)
    ids = list(range(len(records)))
    groups = [records[i:i+3] for i in ids[::3]]

    def report(stage):
        print(stage, len(list(api.root.glob('*.json'))), 'requests saved', flush=True)

    with ThreadPoolExecutor(max_workers=12) as pool:
        plans = dict(zip(meta['ids'], pool.map(lambda g: task_plan(g[0], api), groups)))
        report('Task-only plans')
        active = list(pool.map(lambda r: terminal(r, api, False), records))
        report('Frozen method')
        bypass = run_path(str(BASE / 'final_admission_ablation_v1/trial.py'))['bypass']
        with ExitStack() as stack:
            stack.enter_context(bypass())
            stack.enter_context(patch.object(exclusion_policy, 'exclusion_writer', lambda w, i, m: w))
            off = list(pool.map(lambda r: terminal(r, api, True), records))
        report('Bypass inputs')
        packets = {}
        for i in ids:
            r = records[i]
            task, src = public(r)
            packets[i] = dict(empty=([], {}), raw=(src, {}), off=off[i][2], compiled=active[i][2])

        def generate(job):
            i, key = job
            r = records[i]
            if key == 'deployed':
                return active[i][1]
            if key.startswith('plain_'):
                values = r['history'] if key == 'plain_full' else []
                return api.call(args_for(WRITER, WRITE, {'问题': r['question'], '历史': values}))
            evidence = packets[i][key]
            if evidence is None:
                return None
            return api.wire(controlled(public(r)[0], plans[r['id']], evidence))

        jobs = sorted(((i, k) for i in ids for k in KEYS), key=digest)
        answers = dict(zip(jobs, pool.map(generate, jobs)))
        report('Common and plain writers')

        def mark(job):
            i, answer, j, rubric = job
            r = records[i]
            if rubric == 'use':
                payload = {'问题': r['question'], '偏好': r['history'], '回答': answer}
                return api.call(args_for(j, GRADE, payload), 4)
            payload = {'问题': r['question'], '历史': r['history'], '回答': answer}
            return api.call(args_for(j, SUIT, payload), 1)

        grades = {}
        for rubric in ('use', 'suitable'):
            calls = sorted({(i, a, j, rubric) for (i, _), a in answers.items() if a for j in JUDGES},
                           key=digest)
            grades.update(zip(calls, pool.map(mark, calls)))
            report('Graded ' + rubric)
        labels = list(pool.map(lambda t: label_check(t[0], t[1], api),
                               [(g,j) for g in groups for j in JUDGES]))
        report('Source label checks')
    rows = []
    for i in ids:
        r = records[i]
        arms = {}
        for k in KEYS:
            answer = answers[i, k]
            arm = {'sha': digest(answer) if answer else None}
            for j in JUDGES:
                arm[j] = {rubric: grades.get((i, answer, j, rubric)) for rubric in ('use', 'suitable')}
            if k in PLANNED:
                ev = packets[i][k]
                arm['visible'] = [s['memory_id'] for s in ev[0]] if ev else None
                arm['packet'] = digest(ev) if ev else None
            arms[k] = arm
        rows.append(dict(id=r['id'], role=r['tag'], target=r['position'], plan=bool(plans[r['id']]),
                         route=active[i][0], off_route=off[i][0], arms=arms))
    if phase == 'full':
        assert rows[:len(pilot)] == pilot
    save(directory / (phase + '.json'), rows)
    save(directory / (phase + '_labels.json'), labels)
    print('Coverage rule satisfied:', check_ok(rows), flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('archive', type=Path)
    p.add_argument('directory', type=Path)
    p.add_argument('phase', choices=['check', 'pilot', 'full'])
    p.add_argument('--offline', action='store_true')
    evaluate(**vars(p.parse_args()))
