"""Optional, separate GLM suitability supplement for two failed plain-writer grades."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re

import evaluate as e
from pace import MeasuredClient, final_text

HERE = Path(__file__).resolve().parent


def jobs(root):
    private = root / 'profile49'
    data = json.loads((private / 'full.json').read_bytes())
    assert data == json.loads((HERE / 'full.json').read_bytes())
    g = 'glm-5.3-flash'
    assert [(r['id'], r['role']) for r in data
            if r['arms']['plain_full'][g]['suitable'] is None] == [(115, 'B'), (115, 'C')]
    records, meta = e.build(root.parent / 'rp.zip')
    api = e.Transport(private, True)
    for r, row in zip(records, data):
        if r['id'] != 115 or r['tag'] not in 'BC':
            continue
        assert (r['id'], r['tag']) == (row['id'], row['role'])
        a = row['arms']['plain_full']
        payload = {'\u95ee\u9898': r['question'], '\u5386\u53f2': r['history']}
        answer = api.call(e.args_for(e.WRITER, e.WRITE, payload))
        assert answer and e.digest(answer) == a['sha']
        payload['\u56de\u7b54'] = answer
        args = e.args_for(g, e.SUIT, payload)
        for trial in (0, 1):
            rec = json.loads((private / 'calls' / (e.digest([args, trial])+'.json')).read_bytes())
            assert rec.get('error') and not rec.get('answer')
        assert not (private / 'calls' / (e.digest([args, 2])+'.json')).exists()
        yield row['role'], args, a['sha']


def main(root, live):
    todo = list(jobs(root))
    assert len(todo) == 2
    folder = root / 'supplement_115'
    if live:
        folder.mkdir(exist_ok=True)
        client = MeasuredClient(folder)
        client.wait_on_limit = False
        client.stage = 'supplement_115'

    def recover(job):
        tag, req, answer_id = job
        path = folder / (tag + '.json')
        suffix = ''
        # B's first supplemental reply hit 6,144 tokens without final text.
        # A separate, longer request is only for the outstanding grade.
        if tag == 'B' and not path.exists() and (folder / 'B.claim').exists():
            assert (folder / 'C.json').is_file()
            assert (folder / 'B.claim').read_text() == e.digest(req)
            events = [json.loads(s) for s in (folder / 'timings.jsonl').read_text().splitlines()]
            assert any(not r['ok'] and r['status'] == 200 for r in events[:2])
            req = dict(req, max_tokens=16384)
            path = folder / 'B.extended.json'
            suffix = '.extended'
        if not path.exists():
            if not live:
                return None
            with (folder / (tag + suffix + '.claim')).open('x', encoding='utf8') as claim:
                claim.write(e.digest(req))
            messages = [dict(role='system', content=req['system']), dict(role='user', content=req['prompt'])]
            response = client.complete(messages, **{k:req[k] for k in ('model','temperature','max_tokens')})
            e.save(path, dict(request=e.digest(req), answer=final_text(response), usage=response.get('usage')))
        receipt = json.loads(path.read_bytes())
        assert receipt['request'] == e.digest(req)
        bits = re.sub(r'[\s,\[\]"，]+', '', receipt['answer'])
        assert bits in ('0', '1')
        return dict(id=115, role=tag, arm='plain_full', original_answer=answer_id,
                    request=e.digest(req), response=e.digest(receipt['answer']),
                    grader=req['model'], max_tokens=req['max_tokens'], suitable=int(bits))

    with ThreadPoolExecutor(max_workers=2) as pool:
        values = list(pool.map(recover, todo))
    print('Verified two previously unanswered requests.', [x['suitable'] if x else None for x in values])
    if live:
        assert sum(client.request_counts) <= 2
    if all(values):
        path = HERE / 'supplement115.json'
        if live or path.exists():
            e.save(path, values)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('root', type=Path)
    parser.add_argument('--live', action='store_true')
    args = parser.parse_args()
    main(args.root, args.live)
