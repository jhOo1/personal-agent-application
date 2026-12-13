"""Partition NLSI by the original dialogue and prepare label-free inputs."""
import hashlib
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / 'reports/qamc_contextual_match_v2_20261112'
VALIDATOR = BASE / 'nlsi_guard_execution_v1/freeze_panel.py'
DIGESTS = {
    'val.jsonl': '8e1740ee18740a50304da07129e3beafad45b71d469d6bdec47784b718ffc932',
    'test.jsonl': 'c4eec1704c59bbfdd0168feffcc9aa46109637339ac94dbd443a57b523233843',
    'train.jsonl': '5c1ebb244599592bd965fd9d0458164f9bbb2a4cf44fbe63f04c0759ac14c494',
    'experiments/prompts/DIRECT.txt': 'e099a3262a2914a5d1adbb895f71b20238542924e2f76f1137911e7e184f11ce',
}
PROMPT = 'experiments/prompts/DIRECT.txt'
ARMS = ('empty','full','prior','broad','records','compiled')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pin(path, data):
    if path.exists():
        if json.loads(path.read_bytes()) != data:
            raise ValueError('Immutable input changed: ' + path.name)
    else:
        with path.open('x', encoding='utf8', newline='\n') as stream:
            json.dump(data, stream, ensure_ascii=False, indent=1)
            stream.write('\n')


def verified(root, name):
    data = (root / name).read_bytes()
    if sha(data) != DIGESTS[name]:
        raise ValueError('Unregistered data: ' + name)
    return data


def rows(root, split):
    return [json.loads(s) for s in verified(root, split + '.jsonl').splitlines()]


def norm(row):
    return ' '.join(row['user_utterance'].casefold().split())


def group(row):
    return row['metadata']['dialogue_id']


def blinded(row):
    return dict(question=row['user_utterance'],
                history=[x['nl_instruction'] for x in row['all_standing_instructions']])


def reference(row):
    h = blinded(row)['history']
    if len(h) != len(set(h)):
        raise ValueError('Ambiguous instruction')
    # instruction_id numbers in the two released arrays differ.
    return sorted(h.index(x['nl_instruction']) for x in row['applicable_standing_instructions'])


def choose(earlier, test, n):
    import collections
    previous = {group(x) for x in earlier}
    seen = {norm(x) for x in earlier}
    groups = collections.defaultdict(list)
    for x in test:
        groups[group(x)].append(x)
    chosen = []
    for k in sorted(groups, key=lambda x: sha(('qamc-stand-g1|' + x).encode())):
        if k in previous or any(norm(x) in seen for x in groups[k]):
            continue
        r = min(groups[k], key=lambda x: sha(('qamc-stand-e1|' + x['example_id']).encode()))
        seen.add(norm(r))
        chosen.append(r)
        if len(chosen) == n:
            break
    if len(chosen) != n:
        raise ValueError('Not enough distinct groups')
    return chosen


def cohort(root, phase):
    val = rows(root, 'val')
    if phase == 'pilot':
        import sys
        sys.path.insert(0, str(VALIDATOR.parent))
        try:
            return runpy.run_path(str(VALIDATOR))['sample'](val)[:12]
        finally:
            sys.path.remove(str(VALIDATOR.parent))
    if phase != 'test':
        raise ValueError('Expected pilot or test')
    return choose(val + rows(root, 'train'), rows(root, 'test'), 200)


def manifest(root):
    verified(root, PROMPT)
    sample = dict(sources=DIGESTS)
    for phase in ('pilot','test'):
        batch = cohort(root, phase)
        sample[phase] = [r['example_id'] for r in batch]
        sample[phase + '_sha256'] = sha(json.dumps(list(map(blinded,batch)),ensure_ascii=False,
                                                  separators=(',',':')).encode())
        assert len(batch) == len(set(map(group,batch))) == len(set(map(norm,batch)))
    return sample


if __name__ == '__main__':
    from argparse import ArgumentParser
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--register', action='store_true')
    a = parser.parse_args()
    data = manifest(a.root)
    path = HERE / 'cohort.json'
    if a.register:
        pin(path, data)
    assert data == json.loads(path.read_bytes())
    print('Verified distinct dialogues, pilot and test',len(data['pilot']),len(data['test']))
