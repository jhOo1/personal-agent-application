"""One optional supplementary grade for the sole transport gap in the 47-case panel.

Use python -B recover92.py ROOT for offline verification. --live submits at most
one request for the cached answer. It never reopens the generation job.
The frozen experiment and its grade-as-failure convention remain unchanged.
"""
import argparse
import json
from pathlib import Path
import run as t


def missing_request(root):
    old = root / 'mixed_prior_47'
    data = json.loads((old / 'full.json').read_bytes())
    assert data == json.loads((t.HERE / 'mixed47.json').read_bytes())
    missing = [(r['row'], k, g) for r in data for k, a in r['arms'].items()
               for g, grade in a['grade'].items() if grade is None]
    assert missing == [(92, 'both', 'glm-5.3-flash')]
    i, k, g = missing[0]
    row = next(r for r in data if r['row'] == i)
    entry = row['arms'][k]
    cases, _ = t.prepare(root)
    item = cases[i]
    api = t.Replay(root, old, False)
    task, src = t.public(item['r'])
    plan = t.task_plan(item['r'], api)
    ranks = t.prior(item['r'], api)
    assert ranks == row['prior'] and t.digest(task) == row['question']
    packet = [m for m, role in zip(src, ranks) if role in 'BC'], {}
    w = t.controlled(task, plan, packet)
    assert t.digest(w) == entry['input']
    answer = api.wire(w)
    assert answer and t.digest(answer) == entry['answer']
    grade = t.figure14_wire(item['raw'], answer, root / 'mgen_evaluator.tex')
    req = dict(model=g, temperature=0, max_tokens=16384, messages=grade['messages'])
    for attempt in range(2):
        name = t.digest([req, attempt]) + '.json'
        failure = json.loads((old / 'calls' / name).read_bytes())
        assert failure.get('error') and not failure.get('answer')
        assert not (root / 'calls' / name).exists()
    assert not (old / 'calls' / (t.digest([req, 2]) + '.json')).exists()
    return req, entry['answer'], len(row['labels'])


def recover(root, live):
    req, answer_id, n = missing_request(root)
    folder = root / 'supplement_92'
    result = folder / 'receipt.json'
    if not result.exists():
        if not live:
            print('Verified only missing grade for 92/both/GLM. No supplement yet.')
            return
        from qamc.ustc import final_text
        folder.mkdir(exist_ok=True)
        client = t.MeasuredClient(folder)
        client.wait_on_limit = False
        client.stage = 'supplement_only_92'
        # Never repeat an interrupted submission automatically.
        with (folder / 'claim').open('x', encoding='utf8') as claim:
            claim.write(t.digest(req))
        response = client.complete(**req)
        assert sum(client.request_counts) == 1
        payload = dict(request=t.digest(req), answer=final_text(response),
                       usage=response.get('usage'))
        t.save(result, payload)
    receipt = json.loads(result.read_bytes())
    assert receipt['request'] == t.digest(req)
    parsed = t.parse_figure14(receipt['answer'], n)
    grade = [parsed['Micro'], parsed['Macro']]
    assert all(x is not None for x in grade)
    assert 0 <= grade[0] <= n and int(grade[0] == n) == grade[1]
    public = dict(row=92, arm='both', grader=req['model'], original_answer=answer_id,
                  request=t.digest(req), response=t.digest(receipt['answer']), grade=grade)
    print('Supplemental only', 92, n, grade)
    dst = t.HERE / 'supplement92.json'
    if live or dst.is_file():
        t.save(dst, public)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('root', type=Path)
    parser.add_argument('--live', action='store_true')
    args = parser.parse_args()
    recover(args.root, args.live)
