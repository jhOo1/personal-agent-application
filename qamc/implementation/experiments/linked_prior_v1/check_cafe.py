"""Verify the quiet café case against archived packets, roles and paired grades."""
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent / 'paired_switch_v1'))
from verify_inputs import _guard


def check(folder):
    sys.addaudithook(_guard)
    import freeze as f
    archive = f.Archive(folder)
    target = f.load('linked_prior_v1/frozen')[f.BUILT]['changed'][5]
    row = next(t for t in f.inputs(archive) if t[0]==f.BUILT and list(t[1])==target['key'])
    c = f.replay(archive, *row)
    assert json.loads(json.dumps(f.identity(c))) == target
    old = f.ev.exclusion_policy.exclusion_writer
    observed = []
    def capture(wire, prior, query):
        assert old(wire, prior, query) is wire and f.narrow_writer(wire, prior, query) is wire
        assert f.request(wire)==c['original']
        assert f.request(f.narrow_writer(wire, prior, prior))==c['prior']
        observed.append([(prior[k],query[k]) for k in ('M0','M1','M2','M3')])
        return wire
    with patch.object(f.ev.exclusion_policy,'exclusion_writer',capture):
        f.ev.terminal(c['row'],archive,False)
    assert observed==[[('BAC','BCA'),('ABC','ABC'),('ABC','ABC'),('CAB','BCA')]]
    bodies = []
    for arm, ids in [('original',['M0','M3']),('prior',['M3'])]:
        body = json.loads(c[arm]['messages'][1]['content'])
        assert [s['memory_id'] for s in body.pop('history')]==ids
        assert body['uses'].pop('grounding')==ids
        bodies.append(body)
    assert bodies[0] == bodies[1] and bodies[0]['task_expert']
    single = json.loads((folder/'linked_prior_v1/calls'/ (f.digest(c['prior'])+'.json')).read_bytes())
    original = archive.lookup(c['original'])
    assert f.digest(original)==target['answer']
    assert single['request']==c['prior']
    names=('绿植','花园')
    assert all(w in original and w not in single['answer'] for w in names)
    out = f.load('linked_prior_v1/results')[22]
    assert out['base']==c['base'] and out['labels']=='BAAC'
    for arm, use in [('base','1001'),('prior','0001')]:
        assert len(out[arm]) == 2
        assert all(x==dict(use=use,suitable='1') for x in out[arm].values())
    print("One unchanged plan. Two sources vs one. Rankings and paired grades verified.")


if __name__=='__main__':
    if not __debug__:
        raise SystemExit("Assertions required")
    check(Path(sys.argv[1]))
