"""Collect frozen-controller actions. --live is required for any service call."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from contextlib import nullcontext
import json
import sys
import time
from standing_data import HERE, ARMS, verified, PROMPT, pin, cohort, blinded, manifest, sha
sys.path.insert(0, str(HERE.parent/'paired_switch_v1'))
from collect import ev, MeasuredClient, single_owner
from serve_specialist import uses_specialist

SUFFIX = """
You receive a JSON packet. task.query is the dialogue. history contains the available standing instructions, each with a memory_id. task_expert is a proposed plan. uses may identify grounding facts, expression constraints or influential history (C decisive, B supporting). Treat plan and use hints as advice. The dialogue and applicable standing instructions determine the calls.
Return only the proposed calls, one per line, with no lists or explanations. Use the format GetDomain(slot_name="value", other_slot="value"). Quote every value as a string, including booleans and numbers. Do not execute calls."""
MODEL = 'qwen3.8-flash-next'


def to_wire(system, task, plan, packet):
    history, uses = packet
    user = dict(task=task, task_expert=plan, history=history, uses=uses)
    return ev.core.text_request(system, user, cap=8192)


def parse_lines(text):
    lines = [s.strip() for s in (text or '').strip().splitlines() if s.strip()]
    fence = chr(96)*3
    if len(lines)>=2 and lines[0].lower() in (fence,fence+'python',fence+'text') and lines[-1]==fence:
        lines = lines[1:-1]
    return lines


def key(wire):
    args = {k:v for k,v in wire.items() if k not in ('stream','stream_options')}
    args['model'] = MODEL
    return ev.digest(args)


def indices(src, pkt):
    if pkt is None:
        return None
    view, uses = pkt
    ids = [src.index(v) for v in view]
    assert sorted(set(ids)) == ids
    seen = {s['memory_id'] for s in view}
    refs = (set(uses.get('expression', {})) |
            set(uses.get('influence', {}).get('positions', {})) |
            {v if isinstance(v, str) else v['memory_id'] for v in uses.get('grounding', [])})
    assert refs <= seen and set(uses) <= {'influence', 'expression', 'grounding'}
    return ids


def rank_arms(src, ranks):
    if ranks is None:
        return None,None
    return tuple(([x for x in src if ranks[x['memory_id']][0] in keep],{}) for keep in ('C','BC'))


def prepare(row, api, system):
    task,src = ev.public(row)
    assert ev.entry_render.route(task) == 'advice'
    stages = {}
    def run(label, wire):
        stages[label] = key(wire)
        return api.wire(wire)
    plan_request = ev.core.text_request(ev.PROMPTS['plan'], {'task':task}, cap=4096)
    result = run('plan', plan_request)
    try:
        plan = ev.core.task_plan(result)
    except (ValueError,TypeError,KeyError,AttributeError):
        plan = None
    public = ev.core.public(task,src)
    reader = run('prior',ev.core.text_request(ev.PROMPTS['IPE'],public.payload()))
    try:
        ranks = ev.core.rankings(public,ev.core.parse_object(reader))
    except (ValueError,TypeError,KeyError,AttributeError):
        ranks = None
    prior,broad = rank_arms(src,ranks)
    profile = {'empty':([],{}),'full':(src,{}),'prior':prior,'broad':broad}
    class Trace:
        def wire(self, wire):
            return run('controller-' + str(len(stages)-2),wire)
    action, _, packet = ev.terminal(row,Trace(),True)
    profile['records'] = (packet[0],{}) if packet is not None else None
    profile['compiled'] = packet
    wires = {a:to_wire(system, task, plan, p) for a,p in profile.items() if p is not None}
    log = dict(action=action, specialist=uses_specialist(task), plan=plan is not None,
               stages=stages, visible={a:indices(src,p) for a,p in profile.items()},
               writers={a:key(w) for a,w in wires.items()})
    return log,wires


def batch(api, stage, jobs, execute):
    order = sorted(jobs, key=lambda j:ev.digest(['nlsi-v1',stage,j]))
    workers = min(len(order), api.client.max_workers if api.client else 45)
    if api.client:
        workers = api.client.load_stage(stage,workers)
    print(stage, len(order), 'tasks', workers, 'workers',flush=True)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return dict(zip(order,pool.map(execute,order)))


def collect(inputs,api,system):
    ready = batch(api,'selector',range(len(inputs)),lambda j:prepare(inputs[j],api,system))
    logs, requests = [],{}
    for j in range(len(inputs)):
        row, req = ready[j]
        logs.append(row)
        for a,v in req.items():
            k = key(v)
            assert requests.setdefault(k,v) == v
    print('Inputs', {a:sum(a in x['writers'] for x in logs) for a in ARMS},flush=True)
    outputs = batch(api,'action',requests, lambda k:api.wire(requests[k]))
    for r in logs:
        r['drafts'] = {a:parse_lines(outputs[k]) for a,k in r['writers'].items()}
    return logs


def syntax(lines):
    from native import normalized_calls
    try:
        return bool(lines and normalized_calls(lines))
    except (SyntaxError,TypeError,ValueError):
        return False


def audit(logs):
    return {a:sum(syntax(r['drafts'].get(a)) for r in logs) for a in ARMS}


def pilot_ok(logs):
    counts = audit(logs)
    return len(logs)==12 and min(counts[a] for a in ('full','prior','compiled'))>=10


def controls(root):
    folder = root.parent / 'benchpres-full-qwen'
    assert (folder/'PAUSE').read_text('utf-8-sig').startswith('standing_v1 ')
    assert json.loads((folder/'receipts/status.json').read_bytes())['state'] in ('paused','stopped','incomplete')
    assert time.time() - max((folder/'receipts'/t).stat().st_mtime
                             for t in ('timings.jsonl','status.json')) >= 65
    assert not (root/'PAUSE').exists()


def run(root,phase,live,check):
    root = root.resolve()
    assert root.name=='standing_v1' and not root.is_relative_to(HERE.parents[3])
    assert MODEL == ev.WRITER and __debug__
    source = manifest(root)
    assert json.loads((HERE/'cohort.json').read_bytes()) == source
    inputs = [blinded(r) for r in cohort(root,phase)]
    system = verified(root,PROMPT).decode('utf8').strip() + '\n' + SUFFIX
    for r in inputs:
        t,s = ev.public(r)
        assert ev.entry_render.route(t)=='advice'
        assert set(t)=={'query','current_context','facts'} and s and all(
            set(x)=={'memory_id','text'} for x in s)
        w = to_wire(system,t,None,(s,{}))
        assert w['temperature']==0 and w['max_tokens']==8192
    print('Checked',phase,len(inputs), 'specialist',sum(uses_specialist(ev.public(x)[0]) for x in inputs))
    if check:
        return
    folder = root / phase
    if live:
        controls(root)
        if phase=='test':
            assert pilot_ok(json.loads((root/'pilot/outputs.json').read_bytes()))
            assert time.time()-(root/'pilot/timings.jsonl').stat().st_mtime >= 65
        folder.mkdir(exist_ok=True)
    else:
        assert (folder/'outputs.json').is_file()
    with single_owner(root) if live else nullcontext():
        pin(folder/'run.json',dict(sha=source[phase+'_sha256'],model=MODEL,
                                   system=sha(system.encode()), arms=list(ARMS)))
        api = ev.Transport(folder, True)
        if live:
            class Paced(MeasuredClient):
                def _wait_turn(self,pinned=None):
                    if (root/'PAUSE').exists():
                        self.aborted=True
                    return super()._wait_turn(pinned)
            api.client = Paced(folder)
            assert len(api.client.request_counts) in (3, 4)
        logs = collect(inputs,api,system)
        pin(folder/'outputs.json',logs)
        print('Syntax',audit(logs),flush=True)
        if phase=='pilot':
            print('Pilot passed',pilot_ok(logs))


if __name__=='__main__':
    from argparse import ArgumentParser
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('phase',choices=['pilot','test'])
    flags = parser.add_mutually_exclusive_group()
    flags.add_argument('--live',action='store_true')
    flags.add_argument('--check',action='store_true')
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    run(**vars(parser.parse_args()))
