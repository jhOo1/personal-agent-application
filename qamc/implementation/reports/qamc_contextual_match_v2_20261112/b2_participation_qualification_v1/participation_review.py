"""Check participation errors on development outputs with fully traceable evidence."""
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'b2_packet_writer_cross_v1'))
import trial as cross
from trial import ROOT, READ, sha, trace, ext

RUN = ROOT / HERE.name
PRIVATE = RUN / 'private'
PIN = PRIVATE / 'FROZEN.json'
REG = HERE / 'REGISTRATION.json'
DEPLOY = ROOT / 'b2_packet_writer_cross_v1_deployment'
TAG = 'ParticipationRead'


def freeze():
    deploy = READ(DEPLOY / 'private/FROZEN.json')
    registered = READ(HERE.parent / 'b2_packet_writer_cross_v1/DEPLOYMENT_REGISTRATION.json')
    assert sha(deploy) == registered['freeze']
    settled = READ(DEPLOY / 'private/SETTLED.json')
    assert settled['freeze'] == sha(deploy)
    bodies, grid, missing = {}, [], {}
    for uid, arm, digest in deploy['grid']:
        wire = deploy['bodies'][digest]
        assert sha(wire) == digest
        ref = deploy['refs'].get(digest)
        path = trace.REPO / ref if ref else trace.stage_file(DEPLOY, 'Writer', uid, arm, digest)
        status, answer = trace.receipt(path, wire, deploy['service'], deploy['ids'])
        assert status == settled['statuses'][uid]
        if status != 'OK':
            missing[uid] = status
            continue
        packet = json.loads(wire['messages'][1]['content'])
        item = {'task': packet['task'], 'history': packet['history'], 'answer': answer}
        messages = [{'role':'system','content':(HERE/'reader.txt').read_text().strip()},
                    {'role':'user','content':json.dumps(item, ensure_ascii=False)}]
        request = {**wire, 'messages': messages, 'max_tokens': 2048}
        digest = sha(request)
        bodies[digest] = request
        grid.append([uid, 'AUDIT', digest])
    assert len(grid) + len(missing) == 73
    refs, gaps = cross.sources(bodies, deploy['service'], deploy['ids'])
    assert not gaps.get('index_hits_without_receipt_files')
    frozen = {'service':deploy['service'], 'ids':deploy['ids'], 'limits':{TAG:len(bodies)-len(refs)},
              'grid':grid, 'bodies':bodies, 'refs':refs, 'missing':missing,
              'protocol':sha((HERE/'PROTOCOL.md').read_bytes()), 'deployment':registered['freeze']}
    ext.PROBE.freeze(PIN, frozen)
    ext.PROBE.freeze(REG, {'freeze':sha(frozen), 'allocated':73, 'delivered':len(grid),
                           'unique':len(bodies), 'archive_hits':len(refs)})


def classify(raw, item):
    raw = raw.strip()
    if raw.startswith('```') and raw.endswith('```'):
        raw = raw.split('\n',1)[1].rsplit('```',1)[0]
    obj = json.loads(raw)
    finding = obj['finding']
    if finding == 'NONE':
        return finding, obj
    if finding not in ('HARD','SOFT'):
        return 'INVALID_CLASS', obj
    history = {r['memory_id']:r['text'] for r in item['history']}
    sources = (('task_span',item['task']['query']), ('source_span',history.get(obj.get('source_id'),'')),
               ('answer_span',item['answer']))
    if not all(isinstance(obj.get(k), str) and obj[k].strip() and obj[k] in text for k,text in sources):
        return 'INVALID_QUOTE', obj
    if not all(isinstance(obj.get(k),str) and obj[k].strip() for k in ('participant','alternative','rebuttal')):
        return 'INCOMPLETE', obj
    return finding, obj


def run():
    pin = READ(PIN)
    assert sha(pin) == READ(REG)['freeze'] and pin['protocol'] == sha((HERE/'PROTOCOL.md').read_bytes())
    assert ext.PROBE.read_reference()[1] == pin['service']
    cls = run_path(str(HERE.parent/'scoped_constructive_planning_v1/study.py'))['Dispatch']
    cls.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    cross.RUN = RUN
    replies = cross.stage(cls(pin), TAG, pin['grid'], pin['bodies'], pin['refs'], pin)
    rows = {}
    for uid, arm, h in pin['grid']:
        status, raw = replies[h]
        obj = {}
        if status == 'OK':
            item = json.loads(pin['bodies'][h]['messages'][1]['content'])
            try:
                status, obj = classify(raw, item)
            except (ValueError, KeyError, TypeError, AttributeError):
                status = 'INVALID_JSON'
        rows[uid] = {'status':status, 'reading':obj}
    ext.PROBE.freeze(PRIVATE/'RESULTS.json', rows)
    print(dict(Counter(row['status'] for row in rows.values())))


if __name__ == '__main__':
    PRIVATE.mkdir(parents=True,exist_ok=True,mode=0o700)
    with ext.PROBE.runner_lock(RUN/'runner.lock'):
        {'freeze':freeze,'run':run}[sys.argv[1]]()
