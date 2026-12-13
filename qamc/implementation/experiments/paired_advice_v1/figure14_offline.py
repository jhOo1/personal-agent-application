"""Reconcile the ten changed official explicit/multi profiles. Offline only.

python -X utf8 -B figure14_offline.py             # public score replay
python -X utf8 -B figure14_offline.py PRIVATE     # also match frozen answer and grade receipts

PRIVATE contains receipts-ce3560c2.zip and followup-6cee08e5.zip. No raw
text, row indices or response digests are exported. Each anonymous row
uses the same arm order for both judges. A null use score means missing.
Figure 14 scores are [correct positions, exact answer] for the joint arm
only. The two other arms have no matching Figure 14 receipts in these archives.
"""
from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import argparse
import json
import re
import sys
from unittest.mock import patch
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
MIXED = HERE.parent / 'mixed_prior_v1'
ARMS = ('double', 'restored', 'writer')  # original, restrict records, restrict both
JUDGES = ('glm-5.3-flash', 'deepseek-flash')
FIGURE = ('qwen3.8-flash-next', 'glm-5.3-flash')


def pack(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'))


def digest(obj):
    return sha256(pack(obj).encode()).hexdigest()


def indexed(path):
    values = json.loads(path.read_bytes())
    table = {row['row']: row for row in values}
    assert len(values) == len(table)
    return table


def cohort():
    base = indexed(HERE / 'outcomes.json')
    extra = indexed(HERE / 'additional.json')
    restored = indexed(HERE / 'restored.json')
    packets = indexed(MIXED / 'packet47.json')
    mixed = indexed(MIXED / 'mixed47.json')
    assert len(base) == 47 and base.keys() == extra.keys() == packets.keys() == mixed.keys()
    assert set(restored) == {i for i, p in packets.items()
                             if p['before'] != mixed[i]['arms']['compiled']['seen']}
    assert len(restored) == 10
    for i, record in restored.items():
        row, packet = base[i], packets[i]
        joint = mixed[i]['arms']['compiled']
        arms = row['arms']
        arms['double'].update(extra[i]['double'])
        arms['restored'] = record
        assert row['roles'] == mixed[i]['labels']
        assert arms['writer']['sha256'] == arms['qamc']['sha256'] == joint['answer']
        removed = set(packet['before']) - set(joint['seen'])
        assert sorted(removed) == record['removed']
        assert [p for p in packet['before'] if p not in removed] == joint['seen']
        assert [len(removed.intersection(packet['links'][k]))
                for k in ('influence', 'grounding', 'expression')] == record['columns']
        yield i, row, joint


def compact(rows):
    result = []
    for _, row, joint in rows:
        arms = row['arms']
        roles = row['roles']
        lost = arms['restored']['removed']
        suitable, exact = {}, {}
        for judge in JUDGES:
            gold = ''.join('0' if c == 'A' else '1' for c in roles)
            suitable[judge] = [int(arms[k]['orig'][judge]) for k in ARMS]
            use = [arms[k][judge] for k in ARMS]
            assert all(v is None or len(v) == len(roles) and set(v) <= set('01') for v in use)
            exact[judge] = [None if v is None else int(v == gold) for v in use]
        result.append(dict(positions=len(roles), removed=[sum(roles[p] == c for p in lost) for c in 'ABC'],
                           references=arms['restored']['columns'], suitable=suitable, exact=exact,
                           joint_figure14={g: joint['grade'][g] for g in FIGURE}))
    return dict(arms=list(ARMS), profiles=sorted(result, key=digest))


def verify_private(folder, rows):
    """Use public Figure 14 formatting and parsing. Never initialize a client."""
    sys.path.insert(0, str(HERE.parent))
    from bench_completion import rpe
    suit = rpe._literal(HERE / 'run.py', 'SUIT')
    use = rpe._literal(HERE.parent / 'linked_withdrawal_v1/run.py', 'GRADE')
    with ZipFile(folder / 'receipts-ce3560c2.zip') as cache, \
            ZipFile(folder / 'followup-6cee08e5.zip') as other, \
            ZipFile(BytesIO(cache.read('rp.zip'))) as rp:
        raw = json.loads(rp.read(f'RPEval-{rpe.REVISION}/benchmark_dataset/explicit_preference/multi_testset.json'))
        assert len({raw[i]['question'] for i, _, _ in rows}) == 10
        appendix = cache.read('paired46/mgen_evaluator.tex')
        replies, answers = {}, {}
        for z, prefix in [(cache, 'paired46/calls/'), (other, 'paired46/mixed_prior_47/calls/')]:
            for name in z.namelist():
                if name.startswith(prefix) and name.endswith('.json'):
                    text = json.loads(z.read(name)).get('answer')
                    key = Path(name).stem
                    assert replies.setdefault(key, text) == text
                    if text:
                        answers[digest(text)] = text

    def receipt(args, size=None):
        for trial in (0, 1):
            reply = replies.get(digest([args, trial]))
            if not reply:
                continue
            if size is None:
                return reply
            bits = re.sub(r'[\s,\[\]"，]+', '', reply)
            if len(bits) == size and set(bits) <= set('01'):
                return bits
        return None

    verified = Counter()
    original_read = Path.read_bytes
    template = Path('mgen_evaluator.tex')
    for i, row, joint in rows:
        task = raw[i]
        assert task['intent_type'] == row['roles']
        n = len(task['persona'])
        assert len({row['arms'][k]['sha256'] for k in ARMS}) == 3
        for k in ARMS:
            cell = row['arms'][k]
            text = answers[cell['sha256']]
            verified['answer'] += 1
            for g in JUDGES:
                for prompt, name, size, value in [(suit, '历史', 1, cell['orig'][g]),
                                                   (use, '偏好', n, cell[g])]:
                    payload = {'问题': task['question'], name: task['persona'], '回答': text}
                    args = dict(model=g, system=prompt, prompt=pack(payload), temperature=0, max_tokens=6144)
                    assert receipt(args, size) == value
                    if value is not None:
                        verified['suitable' if size == 1 else 'use'] += 1
            # Read the pinned appendix from the ZIP without extracting any files.
            with patch.object(Path, 'read_bytes', lambda p: appendix if p == template else original_read(p)):
                req = rpe.figure14_wire(task, text, template)
            for g in FIGURE:
                reply = receipt(dict(model=g, temperature=0, max_tokens=16384, messages=req['messages']))
                if k == 'writer':
                    score = rpe.parse_figure14(reply, n)
                    assert [score['Micro'], score['Macro']] == joint['grade'][g]
                    verified['figure14'] += 1
                else:
                    assert reply is None
                    verified['unscored_figure14'] += 1
    assert verified == dict(answer=30, suitable=60, use=58, figure14=20, unscored_figure14=40)
    print('Receipt checks', dict(verified))


def report(data):
    profiles = data['profiles']
    assert len(profiles) == 10 and data['arms'] == list(ARMS)
    out = dict(arms=data['arms'], profiles=len(profiles), positions=sum(v['positions'] for v in profiles))
    for key in ('removed', 'references'):
        out[key] = list(map(sum, zip(*(v[key] for v in profiles))))
    out['multi_channel'] = sum(sum(n > 0 for n in v['references']) > 1 for v in profiles)
    for g in JUDGES:
        pairs = [v['suitable'][g] for v in profiles]
        valid = [v['exact'][g] for v in profiles if None not in v['exact'][g]]
        out[g] = dict(suitable=list(map(sum, zip(*pairs))), complete_use_profiles=len(valid),
                      exact=list(map(sum, zip(*valid))), joint_vs_records=[
                          sum(v[2] > v[1] for v in pairs), sum(v[2] < v[1] for v in pairs)])
    out['joint_figure14'] = {g: list(map(sum, zip(*(v['joint_figure14'][g] for v in profiles))))
                             for g in FIGURE}
    return out


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O to keep the checks enabled.')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('private', type=Path, nargs='?')
    args = cli.parse_args()
    fixed = list(cohort())
    summary = compact(fixed)
    assert summary == json.loads((HERE / 'projection10.json').read_bytes())
    if args.private:
        verify_private(args.private, fixed)
    print(json.dumps(report(summary), indent=2))
