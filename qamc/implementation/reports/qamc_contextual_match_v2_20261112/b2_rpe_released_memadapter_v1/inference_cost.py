"""Replay inference usage on the three-arm joint RPEval panel. Run from the study repository root."""
import argparse
from collections import defaultdict
from functools import lru_cache
import json
import os
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
if __name__ == '__main__' and not os.environ.get('QAMC_COST_REPLAY_ENV'):
    launcher = (HERE / 'trial.sh').read_text()
    line = 'script="$1/released_comparison.py"'
    if launcher.count(line) != 1:
        raise ValueError('Registered launcher changed')
    os.environ['QAMC_COST_REPLAY_ENV'] = '1'
    os.execvp('bash', ['bash', '-c', launcher.replace(line, 'script="$1/inference_cost.py"'),
                       str(HERE / 'trial.sh'), *sys.argv[1:]])

import external_matrix as controls
import released_comparison as rel
import terminal_appendix as appendix
from closure_comparators import offline
from packet_outcomes import native
from receipts import receipt
from strict_cost import usage

read, sha, require = rel.READ, rel.sha, rel.require
G, S, M = rel.static.DYNAMIC, rel.static.STATIC, rel.ARM
TRACKS = rel.TRACKS


class RecordedStages:
    def __init__(self, root, done):
        self.paths = {}
        records = {(r['unit']['stage'], r['unit']['root_id'], r['unit']['method']): r for r in done['ledger']}
        origins = done.get('physical_origins', done.get('origins'))
        for stage, rows in origins.items():
            for uid, arm, donor, method, h in rows:
                rec = records[stage, donor, method]
                require(rec['request_sha256'] == h, 'Physical assignment mismatch')
                path = root / stage / 'visible' / rel.ext.PROBE.sampling_key(rec['unit']) / 'record.json'
                self.paths[stage, uid, arm] = (h, path)
        for stage, rows in done.get('donor_plans', done.get('plans', {})).items():
            for uid, arm, h, *origin in rows:
                path = origin[-1]
                key = stage, uid, arm
                if path:
                    require(key not in self.paths, 'Ambiguous receipt')
                    self.paths[key] = (h, rel.REPO / path)
                else:
                    require(self.paths[key][0] == h, 'Archive/draw plan mismatch')

    def get(self, stage, uid, arm, expected):
        h, p = self.paths[stage, uid, arm]
        require(h == expected, 'Assigned wire differs from reconstruction')
        return p


@lru_cache(maxsize=None)
def verified(path, service):
    wire = read(path.with_name('request.json'))
    rec = read(path)
    reply = receipt(str(path), wire, service)
    return rec, reply


def summarize(paths, service):
    def count(items):
        obj = usage([verified(p, service)[0] for p in items])
        obj['calls'] = obj.pop('physical')
        return obj
    unique = sorted(set(paths))
    return {'logical': count(paths), 'unique_physical_receipts': count(unique),
            'distinct_request_hashes': len({verified(p, service)[0]['request_sha256'] for p in unique})}


def aggregate():
    src = rel.static
    frozen = read(src.PARENT / 'private/FROZEN.json')
    dyn, stat, mem = [read(p) for p in (src.PARENT / 'private/SETTLED.json', src.SETTLED, rel.SETTLED)]
    static_pin, mem_pin = read(src.PIN), read(rel.PIN)
    service = frozen['service']
    require(sha(frozen) == dyn['freeze'] == static_pin['parent'] == mem_pin['parent'] and
            sha(dyn) == static_pin['settlement'] and sha(static_pin) == stat['freeze'] == mem_pin['static'] and
            sha(mem_pin) == mem['freeze'] == read(HERE / 'REGISTRATION.json')['freeze'], 'Unbound trial')
    legacy = read(src.HERE / 'ROUTER_AND_PLAN_COST.json')
    require(legacy == controls.controls(frozen), 'Original 216-task plan/router audit changed')
    cards = {u:c for u,c in frozen['cards'].items() if c['domain'] == 'RPEval'}
    policies = {a:{r['uid']:r for r in done['rows'] if r['method'] == a and r['uid'] in cards}
                for a, done in ((G,dyn),(S,stat),(M,mem))}
    for a in (G,S):
        require(sha(policies[a]) == mem_pin['reference_rows'][a], 'Comparator endpoints changed')
    joint = [u for u,c in cards.items() if all(native(c, policies[a][u], t) is not None
                                               for a in (G,S,M) for t in TRACKS)]
    require(len(joint) == 148 and sum(cards[u]['positions'] for u in joint) == 809, 'Unexpected support')
    ds, ss, ms = [RecordedStages(root, done) for root, done in
                  ((src.PARENT,dyn),(src.RUN,stat),(rel.RUN,mem))]
    driver = run_path(str(src.SOURCE))
    adapter = rel.MemAdapterBridge(rel.LIB)
    require({k:sha(v) for k,v in adapter.blobs.items()} == mem_pin['blobs'], 'Author sources changed')
    costs = {a:defaultdict(list) for a in (G,S,M)}
    grades = {a:defaultdict(list) for a in (G,S,M)}
    def add(target, a, stage, p, h):
        record, reply = verified(p, service)
        require(record['request_sha256'] == h, 'Wrong physical request')
        target[a][stage].append(p.resolve())
        return reply
    for u in joint:
        c = cards[u]
        for lane, name in [('Plan','ExtensionPlan'),('Router','ExtensionRoute')]:
            origin = (rel.REPO / c['controls_origin']).parents[1]
            wire = controls.jobs_for(c,name)
            if origin.name == 'generalist_compute_control_v1':
                origin = rel.ROOT / 'shared_task_expert_v1'
                name = 'SharedPlan' if lane == 'Plan' else 'MemoryRoute'
            p, = controls.control_paths(origin,name)[sha(wire)]
            add(costs,G,lane,p,sha(wire))
            if lane == 'Plan':
                add(costs,S,lane,p,sha(wire))
        changed = static_pin['cards'][u]['changed']
        for a in (G,S):
            use_static = a == S and changed
            stages, method = (ss,S) if use_static else (ds,G)
            f = src.public_card(c) if a == S else c
            prep = driver['proposal_request'](f,G)
            if prep is not None:
                h = sha(prep)
                p = stages.get(src.PREP if use_static else driver['PREP'],u,method,h)
                reply = add(costs,a,'Preparation',p,h)
            else:
                reply = None
            packet, _, close = driver['incumbent'](f,reply)
            wire, permission, _ = driver['deployed'](f,packet,close)
            row = policies[a][u]
            require(sha(wire) == row['actor_request_sha256'], 'Cannot reproduce writer input')
            p = stages.get(src.WRITE if use_static else driver['WRITE'],u,method,sha(wire))
            reply = add(costs,a,'Writer',p,sha(wire))
            require(driver['guarded_delivery'](reply['answer'],permission,c['sources']) == row['answer'],
                    'Writer delivery does not match graded answer')
        task = rel.PublicTask('', c['task']['query'], tuple(rel.Memory(s['memory_id'],s['text']) for s in c['sources']))
        prior = None
        for i, stage in enumerate(rel.NAMES[:3],1):
            tag = f'Stage{i}'
            h = sha(rel.build_wire(adapter,task,tag,prior))
            p = ms.get(stage,u,M,h)
            text = add(costs,M,stage,p,h)['answer']
            if i < 3:
                prior = adapter.parse(task,tag,text)
            else:
                require(text.strip() == policies[M][u]['answer'], 'MemAdapter delivery differs')
        for a, stages, method in ((G,ds,G),(S,ss if changed else ds,S if changed else G),(M,ms,M)):
            row = policies[a][u]
            for t in TRACKS:
                h = sha(appendix.grade_wire(c,t,row['answer']))
                p = stages.get(t,u,method,h)
                reply = add(grades,a,t,p,h)
                score = rel.ext.RPE_HELP['CROSS']['score'](reply,c['positions'],t)
                require(score == row['scores'][t], 'Judge response does not reproduce settled score')

    def tables(collection):
        per_arm = {}
        all_paths = []
        for a, stages in collection.items():
            paths = [p for group in stages.values() for p in group]
            per_arm[a] = {'components': {k:summarize(v,service) for k,v in stages.items()},
                          'total':summarize(paths,service)}
            all_paths.extend(paths)
        return {'methods':per_arm,'all_methods_union':summarize(all_paths,service)}
    return {'freeze':mem['freeze'],'assigned':len(cards),'joint_tasks':len(joint),'positions':809,
            'source_groups':len({cards[u]['group'] for u in joint}),
            'static_changed_preparation_tasks':sum(static_pin['cards'][u]['changed'] for u in joint),
            'inference':tables(costs),'evaluation_only':tables(grades),
            'logical_unit':'Charge the exact observed receipt for each required task-stage assignment.',
            'physical_unit':'Count each distinct original receipt once within the indicated scope; independent draws of identical wire bytes remain separate.',
            'new_model_requests':0}


if __name__ == '__main__':
    sys.addaudithook(offline)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action', choices=('write','check'))
    args = cli.parse_args()
    out = aggregate()
    path = HERE / 'INFERENCE_COST.json'
    if args.action == 'write' and not path.exists():
        with path.open('x') as stream:
            json.dump(out,stream,sort_keys=True,indent=2)
            stream.write('\n')
    require(read(path) == out, 'Published inference cost differs')
    print(json.dumps({a:v['total']['logical']['reported_tokens'] for a,v in out['inference']['methods'].items()}))
