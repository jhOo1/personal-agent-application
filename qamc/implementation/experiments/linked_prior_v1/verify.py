"""Offline validation of the two frozen comparisons and the 80-profile tables."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import argparse
import json
from zipfile import ZipFile

from panels import report

HERE = Path(__file__).resolve().parent
SOURCES = HERE.parent / 'profile_switch_v1'
JUDGES = ('glm-5.3-flash', 'deepseek-flash')
COLUMNS = ('empty', 'raw', 'prior', 'compiled')


def read(path):
    return json.loads(path.read_bytes())


def grade(arm):
    return ''.join((arm[j]['use'] or '----') + (arm[j]['suitable'] or '-') for j in JUDGES)


def mask(arm):
    visible = arm['visible']
    assert visible == [f'M{i}' for i in range(4) if f'M{i}' in visible]
    return ''.join('1' if f'M{i}' in visible else '0' for i in range(4))


def originals():
    def indexed(name):
        items = read(SOURCES / name)
        out = {(r['id'], r['role']): r for r in items}
        assert len(items) == len(out) == 80
        return out
    planned = indexed('prior_full.json')
    null = indexed('noplan_full.json')
    assert planned.keys() == null.keys()
    corrected = deepcopy(planned)
    for rec in read(SOURCES / 'recovered.json'):
        arms = corrected[rec['id'], rec['role']]['arms']
        assert arms[rec['key']]['sha'] == rec['sha']
        for arm in arms.values():
            if arm['sha'] == rec['sha']:
                g = arm[rec['judge']]
                assert g[rec['endpoint']] is None
                g[rec['endpoint']] = rec['value']
    return planned, null, corrected


def compact():
    planned, null, corrected = originals()
    groups = []
    for i in sorted({k[0] for k in planned}):
        records = []
        for tag in 'ABCD':
            key = i, tag
            p, n = planned[key], null[key]
            assert p['labels'] == n['labels']
            arms = p['arms']
            assert arms['gate'] == arms['raw' if arms['compiled']['visible'] else 'empty']
            assert mask(arms['prior']) == ''.join(str(int(c == 'C')) for c in p['prior'])
            record = dict(labels=p['labels'], visible=mask(arms['compiled']), prior=mask(arms['prior']),
                          planned=[grade(arms[k]) for k in COLUMNS],
                          no_plan=[grade(n['arms'][k]) for k in COLUMNS])
            updates = {str(j): grade(corrected[key]['arms'][k]) for j,k in enumerate(COLUMNS)
                       if corrected[key]['arms'][k] != arms[k]}
            if updates:
                record['recheck'] = updates
            records.append(record)
        groups.append(dict(overlap=i == 147, rows=records))
    return sorted(groups, key=lambda g: sha256(json.dumps(g,sort_keys=True).encode()).hexdigest())


def verify_private(private):
    """Match stored answer digests and each original and new score by exact request."""
    from freeze import Archive, BUILT, digest, prepare, scoring, parse, request, ev
    archive = Archive(private)
    cases, registered = prepare(archive)
    assert json.loads(json.dumps(registered)) == read(HERE / 'frozen.json')
    new = private / 'linked_prior_v1'
    events = [json.loads(s) for s in (new / 'timings.jsonl').read_text().splitlines()]
    records = {p.stem: read(p) for p in (new / 'calls').glob('*.json')}
    assert len(events) == len(records) == 41 and all(e['ok'] for e in events)
    assert Counter(r['stage'] for r in records.values()) == {'writer': 9, 'grade': 32}
    assert all(digest(r['request']) == k and r['status']=='complete' and r['answer']
               for k,r in records.items())
    reconstructed = []
    used = set()
    for c in cases:
        same = c['original'] == c['prior']
        r = dict(panel=c['panel'], labels=c['labels'], eligible=c['eligible'], projected=c['projected'],
                 same=same, base=c['base'], prior=None, same_answer=True)
        if not same:
            w = digest(c['prior'])
            assert records[w]['request'] == c['prior'] and records[w]['stage'] == 'writer'
            text = records[w]['answer']
            used.add(w)
            r.update(prior={}, same_answer=digest(text) == c['answer'])
            for judge, field, args, size in scoring(c, text, archive):
                g = digest(args)
                assert records[g]['request'] == args and records[g]['stage'] == 'grade'
                score = parse(records[g]['answer'], size, len(c['labels']))
                assert score is not None
                r['prior'].setdefault(judge, {})[field] = score
                used.add(g)
        reconstructed.append(r)
    assert used == set(records)
    assert sorted(reconstructed, key=digest) == read(HERE / 'results.json')

    # The null-plan run and the two historical rechecks used a separate cache.
    later = Archive.__new__(Archive)
    with ZipFile(private / 'receipts-ce3560c2.zip') as z:
        later.answers = {Path(k).stem: json.loads(z.read(k)).get('answer') for k in z.namelist()
                         if k.startswith('paired46/plan_check/calls/') and k.endswith('.json')}
    p, n, recovered = originals()
    signatures = {}
    for c in cases:
        if c['panel'] != BUILT:
            continue
        i = c['key']
        task, src = ev.public(c['row'])
        plan = ev.task_plan(c['row'], archive)
        assert plan
        fields = json.loads(c['original']['messages'][1]['content'])
        expected = (fields['history'], fields['uses'])
        prior = [s for j,s in enumerate(src) if p[i]['prior'][j] == 'C']
        packets = dict(empty=([],{}), raw=(src,{}), prior=(prior,{}), compiled=expected)
        for k, evidence in packets.items():
            cell = p[i]['arms'][k]
            assert digest(evidence) == cell['packet']
            assert [r['memory_id'] for r in evidence[0]] == cell['visible']
            for with_plan, cache, source in [(True,archive,p), (False,later,n)]:
                wire = request(ev.controlled(task, plan if with_plan else None, evidence))
                assert wire['model'] == 'qwen3.8-flash-next'
                assert (wire['temperature'], wire['max_tokens']) == (0,8192)
                a = source[i]['arms'][k]
                answer = cache.lookup(wire)
                assert answer and digest(answer) == a['sha'], (i, k, with_plan)
                msg = json.loads(wire['messages'][1]['content'])
                assert msg == dict(task=task, task_expert=plan if with_plan else None,
                                   history=evidence[0], uses=evidence[1])
                static = digest([{**wire, 'messages':None}, wire['messages'][0], task, plan])
                assert signatures.setdefault(i[0],static) == static
                for judge, endpoint, args, size in scoring(c, answer, archive):
                    observed = parse(cache.lookup(args, size), size, len(c['labels']))
                    assert observed == a[judge][endpoint], (i, k, judge, endpoint, with_plan)
                    if with_plan and observed is None:
                        fixed = parse(later.lookup(args, size), size, len(c['labels']))
                        assert fixed is not None and fixed == recovered[i]['arms'][k][judge][endpoint]
    assert len(signatures) == 20
    print('Verified all frozen requests, 41 new receipts and both plan conditions.')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('private', nargs='?', type=Path)
    args = cli.parse_args()
    assert compact() == read(HERE / 'panels.json')
    tables = report()
    assert tables['planned'] == [['Empty',60,34,49,36], ['Full',79,17,74,23], ['Gate',77,28,71,38],
                                 ['Prior Drive',77,45,67,51], ['Compiled',77,32,71,40]]
    assert tables['no_plan'] == [['Empty',54,30,46,30], ['Full',80,3,75,5], ['Gate',78,24,71,28],
                                 ['Prior Drive',76,44,74,45], ['Compiled',77,31,69,33]]
    assert tables['rechecked'] == [['Empty',61,34,49,36]] + tables['planned'][1:]
    assert tables['screened57'] == [['Empty',46,30,40,31], ['Full',56,12,52,14], ['Gate',54,24,49,28],
                                    ['Prior Drive',54,36,49,41], ['Compiled',55,29,50,33]]
    if args.private:
        verify_private(args.private)
    print('Public profile tables verified.')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O to keep assertions enabled.')
    main()
