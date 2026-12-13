"""Rebuild call counts and model-reported token use for the 47 common-writer controls.

Use python -B budget47.py ROOT [--write]. All models are replayed locally.
"""
import argparse
import json
from pathlib import Path
import run as t


class Reader:
    def __init__(self, root):
        self.folders = root / 'calls', root / 'mixed_prior_47/calls'
        self.log = []

    def wire(self, wire):
        args = {k: v for k, v in wire.items() if k not in ('stream', 'stream_options')}
        args['model'] = t.WRITER
        for folder in self.folders:
            for trial in range(2):
                path = folder / (t.digest([args, trial]) + '.json')
                if not path.is_file():
                    continue
                receipt = json.loads(path.read_bytes())
                if not receipt.get('answer'):
                    continue
                usage = receipt['usage']
                total = usage['total_tokens']
                assert total == usage['prompt_tokens'] + usage['completion_tokens']
                self.log.append((t.digest(args), total))
                return receipt['answer']
        raise RuntimeError('Incomplete receipt')

    def pop(self):
        entries, self.log = self.log, []
        return entries


def account(root):
    data = json.loads((root / 'mixed_prior_47/full.json').read_bytes())
    assert data == json.loads((t.HERE / 'mixed47.json').read_bytes())
    cases, _ = t.prepare(root)
    result = []
    for row in data:
        i = row['row']
        case = cases[i]
        item = case['r']
        api = Reader(root)
        act, text, packet = t.terminal(item, api, False)
        assert act == row['route'] and t.digest(text) == case['original']
        # Only charge deployed calls before the native writer. All arms below
        # use the common planned writer. The plan can be shared with selection.
        front = api.pop()[:-1]
        plan = t.task_plan(item, api)
        planner = api.pop()
        ranks = t.prior(item, api)
        prior = api.pop()
        assert (t.digest(plan) if plan else None) == row['plan'] and ranks == row['prior']
        task, src = t.public(item)
        arms = {'full': (src, {}), 'compiled': packet}
        for key, roles in [('drive', 'C'), ('both', 'BC')]:
            arms[key] = ([m for m, y in zip(src, ranks) if y in roles], {})
        record = dict(row=i, arms={})
        for k, e in arms.items():
            wire = t.controlled(task, plan, e)
            orig = row['arms'][k]
            assert t.digest(wire) == orig['input']
            assert t.digest(api.wire(wire)) == orig['answer']
            writer = api.pop()
            assert len(writer) == len(planner) == len(prior) == 1
            selection = front if k == 'compiled' else (prior if k != 'full' else [])
            used = dict(selection + planner + writer)
            record['arms'][k] = [len(used), sum(used.values()), writer[0][1]]
        result.append(record)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('root', type=Path)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    report = account(args.root)
    out = t.HERE / 'cost47.json'
    if args.write:
        out.write_text(json.dumps(report, separators=(',', ':')) + '\n', encoding='utf8')
    assert json.loads(out.read_bytes()) == report
    for k in t.ARMS:
        print(k, [sum(col) for col in zip(*(r['arms'][k] for r in report))])
