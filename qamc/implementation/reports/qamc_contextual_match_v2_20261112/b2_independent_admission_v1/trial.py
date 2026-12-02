"""Independent IPE/MLE admission on the frozen, exposed General-One development roster."""
import argparse
from collections import Counter, defaultdict
import tempfile
from contextlib import contextmanager
from functools import lru_cache
import json
import os
from pathlib import Path
from runpy import run_path
import sqlite3
import sys
from unittest.mock import patch

from admission import eligible, estimator_wire, writer_choice, KINDS, PROMPT_FOLDER
from closure_audit import GradeCapture, compiled_closed, transfer_context
from closure_comparators import offline
from packet_outcomes import native, TRACKS
from qamc.pa.core import Memory, PublicTask
from receipts import receipt
from regression import grade_jobs, guarded_delivery
from strict_cost import usage
import external_matrix as control_source
import static_trial as parent

HERE = Path(__file__).resolve().parent
REPO, ROOT, BASE = parent.REPO, parent.ROOT, parent.PARENT
RUN = ROOT / HERE.name
PRIVATE = RUN / 'private'
PIN, REG, SETTLED = PRIVATE / 'FROZEN.json', HERE / 'REGISTRATION.json', PRIVATE / 'SETTLED.json'
GENERAL = parent.DYNAMIC
RANK, WRITER = 'IndependentRanking', 'ClosedWriter'
GRADES = parent.GRADES
read, sha, ext, require = parent.READ, parent.sha, parent.ext, parent.require
BLOCK = ('seal','reserv','holdout','heldout','held_out','held-out','confirm','phase_check','phase-check','shadow')
FIXED = ROOT / 'b2_fixed_content_closure_v1'


def journals():
    found = []
    for area in ('runs','reports'):
        for folder, dirs, files in os.walk(REPO / area):
            dirs[:] = sorted(n for n in dirs if n not in ('visible','.git','__pycache__',HERE.name)
                             and not any(word in n.casefold() for word in BLOCK))
            if 'samples.sqlite' in files:
                found.append(str((Path(folder)/'samples.sqlite').relative_to(REPO)))
    return sorted(found)


def by_physical(run, done):
    result = {}
    for r in done['ledger']:
        unit = r['unit']
        key = unit['stage'], unit['root_id'], unit['method']
        require(key not in result, 'Duplicate physical sample')
        result[key] = str((run / key[0] / 'visible' / ext.PROBE.sampling_key(unit) / 'record.json').relative_to(REPO))
    return result


def original_endpoints(frozen, done):
    cards = frozen['cards']
    base = {r['uid']:r for r in done['rows'] if r['method'] == GENERAL}
    require(base.keys() == cards.keys() and Counter(c['domain'] for c in cards.values()) == parent.ROSTER,
            'Changed 216-task exposed assignment')
    physical = by_physical(BASE,done)
    paths = {u:(physical['PacketWriter',du,da],h)
             for u,a,du,da,h in done['physical_origins']['PacketWriter'] if a == GENERAL}
    endpoints, jobs, closed = {}, {}, {}
    for u,c in cards.items():
        path, h = paths[u]
        w = read((REPO/path).with_name('request.json'))
        r = base[u]
        tr = done['traces'][u][GENERAL]
        pkt, perm = tr['writer_packet'], tr['permission_packet']
        require(sha(w) == h == r['actor_request_sha256'] and json.loads(w['messages'][1]['content']) == pkt
                and pkt['task_expert'] == c['plan'] and pkt['task'] == c['task']
                and pkt['history'] == [s for s in c['sources'] if s['memory_id'] in r['visible_ids']],
                'Unbound baseline writer or visible sources')
        reply = receipt(path,w,frozen['service'])
        require(reply['status'] == r['actor_status'] and reply['answer'] == r['raw_answer'] and
                (reply['answer'] is None or guarded_delivery(reply['answer'],perm,c['sources']) == r['answer']),
                'Baseline physical response or rendering changed')
        t = c['task']
        task = PublicTask(u,t['query'],tuple(Memory(s['memory_id'],s['text']) for s in c['sources']),
                          t['current_context'],tuple(t['facts']))
        endpoints[u] = (task,w,pkt,perm)
        if eligible(pkt):
            closed[u] = compiled_closed(w,pkt)
            for kind in KINDS:
                jobs[u,kind] = estimator_wire(task,kind)
    return base,endpoints,jobs,closed


def grade_aliases(cards, done):
    """The original logical grade may point to another UID's shared physical sample."""
    found = {}
    paths = by_physical(BASE,done)
    for stage in GRADES:
        for u,a,du,da,h in done['physical_origins'][stage]:
            if u in cards:
                found.setdefault((u,h),paths[stage,du,da])
    fixed = read(FIXED / 'private/STRICT_SETTLED.json')
    qual = read(FIXED / 'private/QUALIFICATION.json')
    require(sha(read(FIXED / 'private/STRICT_FROZEN.json')) == fixed['freeze'], 'Unbound fixed writers')
    phys = by_physical(FIXED,fixed)
    for stage, meta in fixed['grader_provenance'].items():
        for u,a,p in meta.get('references',[]):
            if u in cards:
                found.setdefault((u,read(REPO/p)['request_sha256']),p)
        for u,a,du,da,h in meta.get('assigned',[]):
            if u in cards:
                found.setdefault((u,h),phys[stage,du,da])
    for u in cards:
        for row in (qual['rows'][u][a] for a in ('DYNAMIC','CLOSED_E')):
            for field,p in row['grade_paths'].items():
                if p: found.setdefault((u,row['grade_request_sha256'][field]),p)
    return found


def archive(jobs, index, service, roster, stage, aliases=None):
    """Read headers only for exact request hashes on enrolled tasks or hash-addressed sources."""
    if not jobs:
        return {}, set()
    unique = {sha(w):w for w in jobs.values()}
    allowed = set(roster) | set(unique)
    hashes, ids = json.dumps(sorted(unique)), json.dumps(sorted(allowed))
    hits, other = defaultdict(dict), set()
    sql = """SELECT unit_key,request_sha,json_extract(unit_json,'$.root_id') FROM samples
        WHERE request_sha IN (SELECT value FROM json_each(?))
        AND json_extract(unit_json,'$.root_id') IN (SELECT value FROM json_each(?))"""
    for name in index:
        dbfile = REPO / name
        with sqlite3.connect(dbfile.as_uri()+'?mode=ro',uri=True) as db:
            if not {'unit_key','request_sha','unit_json'} <= {r[1] for r in db.execute('PRAGMA table_info(samples)')}:
                continue
            for key,h,u in db.execute(sql,(hashes,ids)):
                path = dbfile.parent/'visible'/key/'record.json'
                require(path.is_file(), 'Physical archive missing; do not repeat unresolved request')
                rec = read(path)
                require(rec['unit']['root_id'] == u and read(path.with_name('request.json')) == unique[h],
                        'Stored request differs from indexed wire')
                if rec['reference_config_sha256'] != service:
                    other.add(h)
                    continue
                require(rec['status'] != 'PENDING_DELIVERY_UNKNOWN','Archive has unresolved pending delivery')
                p = str(path.relative_to(REPO))
                hits[h][p] = (u,rec.get('started_unix',0))
    plans = {}
    tasks_for = defaultdict(set)
    for (u,a),w in jobs.items():
        tasks_for[sha(w)].add(u)
    for k,w in jobs.items():
        u, a = k
        h = sha(w)
        choices = hits[h]
        if stage in GRADES:
            alias = (aliases or {}).get((u,h))
            if alias:
                require(receipt(alias,w,service)['status'] != 'PENDING_DELIVERY_UNKNOWN', 'Unsettled historical grade')
                plans[k] = alias
                continue
            choices = {p:v for p,v in choices.items() if v[0] == u}
        if choices:
            plans[k] = min(choices,key=lambda p:(choices[p][0] not in tasks_for[h],choices[p][1],p))
    return plans,other


def donor_plan(jobs,hits):
    return [[u,a,sha(w),hits.get((u,a))] for (u,a),w in sorted(jobs.items())]


def code_hashes():
    paths = [HERE/n for n in ('trial.py','run.sh','admission.py','PROTOCOL.md')]
    paths += [PROMPT_FOLDER/(k.lower()+'.md') for k in KINDS]
    paths += [REPO/'proposals/qamc_rpr_cross_benchmark/core.py',PROMPT_FOLDER/'engine.py',
              parent.SOURCE,HERE.parent/'b2_fixed_content_closure_v1/closure_audit.py',
              HERE.parent/'routed_expert_extension_roster_v1/extension_trial.py']
    return {str(p.relative_to(REPO)):sha(p.read_bytes()) for p in paths}


def collect():
    f = read(BASE/'private/FROZEN.json')
    done = read(BASE/'private/SETTLED.json')
    require(sha(f) == done['freeze'] == parent.ORIGINAL and f['service'] == ext.PROBE.read_reference()[1],
            'Wrong parent or service')
    rows, endpoints, jobs, closed = original_endpoints(f,done)
    prior = read(PIN) if PIN.exists() else None
    index = prior['journals'] if prior else journals()
    candidates = {(u,'CLOSE'):w for u,w in closed.items()}
    first = {}
    ctx = transfer_context(f['cards'])
    aliases = grade_aliases(f['cards'],done)
    def lock_pool(stage,pool):
        if prior:
            plan = prior['preflight'][stage]
            hits = {(u,a):p for u,a,h,p in plan['plan'] if p}
            other = set(plan['other_service_hashes'])
        else:
            hits,other = archive(pool,index,f['service'],f['cards'],stage,aliases)
        first[stage] = {'plan':donor_plan(pool,hits),'other_service_hashes':sorted(other)}
        for key,p in hits.items():
            receipt(p,pool[key],f['service'])
    lock_pool(RANK,jobs)
    lock_pool(WRITER,candidates)
    possible = []
    unknown_writers = []
    for u,a,h,path in first[WRITER]['plan']:
        if not path:
            unknown_writers.append(u)
            continue
        reply = receipt(path,closed[u],f['service'])
        if reply['status'] != 'OK': continue
        text = guarded_delivery(reply['answer'],endpoints[u][3],f['cards'][u]['sources'])
        if text != rows[u]['answer']:
            possible.append(dict(uid=u,method='CLOSE',benchmark=f['cards'][u]['domain'],answer=text,
                                 actor_status='OK',score=None))
    capture = GradeCapture()
    with patch.object(ext.TRANSFER,'context',ctx.__getitem__):
        grade_jobs(possible,f['cards'],capture)
    pools = {s:{} for s in GRADES}
    for (u,a,field),wire in capture.jobs.items():
        stage = field if field in GRADES[:2] else 'BenchAttrs' if f['cards'][u]['domain']=='BenchPreS' else 'PersistNative'
        name = a if stage == field else a+'/'+field
        pools[stage][u,name] = wire
    for stage,pool in pools.items():
        lock_pool(stage,pool)
    caps = {}
    for stage,entry in first.items():
        missing = [(u,h) for u,a,h,p in entry['plan'] if p is None]
        caps[stage] = len(set(missing)) if stage in GRADES else len({h for u,h in missing})
    for u in unknown_writers:
        domain = f['cards'][u]['domain']
        if domain == 'RPEval':
            for t in GRADES[:2]: caps[t] += 1
        else:
            caps['BenchAttrs' if domain == 'BenchPreS' else 'PersistNative'] += 6 if domain == 'BenchPreS' else 1
    pin = dict(parent=sha(f),settlement=sha(done),service=f['service'],model=f['model'],limits=caps,
               cards={u:{'domain':c['domain'],'eligible':u in closed,'task_sources':sha([c['task'],c['sources']]),
                         'writer':rows[u]['actor_request_sha256'],'permission':sha(endpoints[u][3])}
                      for u,c in f['cards'].items()},preflight=first,journals=index,native_context=sha(ctx),
               code=code_hashes())
    return pin,f['cards'],rows,endpoints,jobs,ctx,aliases


@contextmanager
def physical_engine(pin,live):
    cls = run_path(str(parent.SOURCE))['Draws']
    with patch.dict(cls.__init__.__globals__,HERE=HERE,RUN=RUN,PRIVATE=PRIVATE,PREP='no_independent_redraw'):
        yield cls(pin,live)


class Stages:
    def __init__(self,pin,physical,aliases):
        self.pin, self.physical, self.aliases = pin,physical,aliases
        self.plans = {}
        self.bindings = {}

    def stage(self,stage,jobs,score=False):
        require(stage not in self.plans and score == (stage in GRADES), 'Repeated or invalid stage')
        if stage in (RANK,WRITER):
            lookup = {(u,a):(h,p) for u,a,h,p in self.pin['preflight'][stage]['plan']}
            hits = {}
            for (u,a),w in jobs.items():
                h,p = lookup[u, a if stage == RANK else 'CLOSE']
                require(sha(w) == h, 'Stage differs from preflight')
                if p: hits[u,a] = p
            plan = donor_plan(jobs,hits)
        else:
            file = PRIVATE/(stage+'_DONORS.json')
            if self.physical.live and not file.exists():
                frozen = {(u,h):p for u,a,h,p in self.pin['preflight'][stage]['plan']}
                unknown = {k:w for k,w in jobs.items() if (k[0],sha(w)) not in frozen}
                hits,_ = archive(unknown,self.pin['journals'],self.pin['service'],self.pin['cards'],stage,self.aliases)
                hits.update({k:frozen[k[0],sha(w)] for k,w in jobs.items() if frozen.get((k[0],sha(w)))})
                ext.PROBE.freeze(file,donor_plan(jobs,hits))
            plan = read(file)
            hits = {(u,a):p for u,a,h,p in plan if p}
            require(plan == donor_plan(jobs,hits), 'Original scoring request or first-draw assignment changed')
        reused = {k:receipt(p,jobs[k],self.pin['service']) for k,p in hits.items()}
        missing = {k:w for k,w in jobs.items() if k not in hits}
        reps, links = {}, {}
        for k,w in missing.items():
            identity = (k[0],sha(w)) if score else sha(w)
            links[k] = reps.setdefault(identity,k)
        # Grade sharing is limited to the same task and byte-identical request.
        with patch.dict(type(self.physical).__init__.__globals__,PREP=stage if score else 'no_independent_redraw'):
            fresh = self.physical.stage(stage,{k:jobs[k] for k in reps.values()},score=score)
        physical = by_physical(RUN,{'ledger':self.physical.ledger})
        sources = {(u,a):physical[stage,du,da] for u,a,du,da,h in self.physical.origins[stage]}
        self.bindings[stage] = [[u,a,h,p or sources[links[u,a]]] for u,a,h,p in plan]
        self.plans[stage] = plan
        return {**reused,**{k:fresh[v] for k,v in links.items()}}


def execute(bundle,stages):
    pin,cards,base,inputs,first,ctx,_ = bundle
    ranks = stages.stage(RANK,first)
    choices, rows, todo = {}, {}, {}
    for u,(task,w,pkt,perm) in inputs.items():
        for a in KINDS:
            key = u,a
            reason = 'NOT_TRIGGERED'
            if key not in first:
                action,wire = writer_choice(task,w,pkt,None)
            else:
                rep = ranks[key]
                require(rep['request_sha256'] == sha(first[key]), 'Estimator receipt mismatch')
                reason = rep['status']
                if reason == 'OK':
                    try:
                        action,wire = writer_choice(task,w,pkt,rep['answer'])
                    except (ValueError,TypeError,KeyError,AttributeError):
                        action,reason = 'MISSING','INVALID_FULL_RANK'
                else:
                    action = 'MISSING'
            choices[key] = {'action':action,'estimator_status':reason}
            if action == 'KEEP':
                require(wire == w, 'Retained writer changed')
                rows[key] = {**base[u],'method':a}
            elif action == 'CLOSE':
                todo[key] = wire
            else:
                require(action == 'MISSING', 'Unknown admission action')
                rows[key] = dict(uid=u,method=a,benchmark=cards[u]['domain'],stratum=cards[u]['stratum'],
                                 group=cards[u]['group'],actor_status=reason,answer=None,answer_sha256=None,score=None)
    delivered = stages.stage(WRITER,todo)
    changed = []
    for (u,a),w in todo.items():
        key = u,a
        rep = delivered[key]
        require(rep['request_sha256'] == sha(w), 'Wrong closed writer receipt')
        r = dict(uid=u,method=a,benchmark=cards[u]['domain'],stratum=cards[u]['stratum'],group=cards[u]['group'],
                 actor_status=rep['status'],actor_request_sha256=sha(w),answer=None,answer_sha256=None,score=None)
        if rep['status'] == 'OK':
            text = guarded_delivery(rep['answer'],inputs[u][3],cards[u]['sources'])
            r.update(answer=text,answer_sha256=sha(text),raw_answer_sha256=sha(rep['answer']))
            if text == base[u]['answer']:
                for k in ('score','scores','judge_statuses','score_error','raw_scores'):
                    if k in base[u]: r[k] = base[u][k]
                choices[key]['grade_origin'] = 'same_task_same_baseline_delivery'
            else:
                changed.append(r)
                choices[key]['grade_origin'] = 'bound_native_grades'
        rows[key] = r
    with patch.object(ext.TRANSFER,'context',ctx.__getitem__):
        grade_jobs(changed,cards,stages)
    require(len(rows) == 432, 'Failed assignments must remain present')
    return dict(rows=[rows[k] for k in sorted(rows)],
                choices=[[u,a,v] for (u,a),v in sorted(choices.items())])


def registration(pin):
    triggered = Counter(c['domain'] for c in pin['cards'].values() if c['eligible'])
    require(triggered == {'RPEval':89,'BenchPreS':1,'PersistBench':18}, 'Different admission roster')
    pools = {}
    for stage,entry in pin['preflight'].items():
        rows = entry['plan']
        old = set(entry['other_service_hashes'])
        pools[stage] = {}
        for a in sorted({a for u,a,h,p in rows}):
            items = [(h,p) for u,arm,h,p in rows if arm == a]
            pools[stage][a] = dict(logical=len(items),same_service_receipt=sum(bool(p) for h,p in items),
                                   other_service_only=sum(h in old and not p for h,p in items),
                                   distinct_missing=len({h for h,p in items if not p}))
    return dict(freeze=sha(pin),parent=pin['parent'],model=pin['model'],service=pin['service'],
                assigned_per_arm=parent.ROSTER,triggered_per_arm=triggered,pools=pools,
                new_call_upper_bounds=pin['limits'],code_sha256=pin['code'])


def evaluate(bundle,done):
    pin,cards,base,*_ = bundle
    allrows = {(u,GENERAL):r for u,r in base.items()}
    allrows.update({(r['uid'],r['method']):r for r in done['rows']})
    arms = (GENERAL,*KINDS)
    choices = {(u,a):v for u,a,v in done['choices']}
    result = {}
    for domain, tracks in TRACKS.items():
        domain_ids = [u for u,c in cards.items() if c['domain'] == domain]
        subsets = {'all':domain_ids, 'triggered':[u for u in domain_ids if pin['cards'][u]['eligible']]}
        for s in sorted({cards[u]['stratum'] for u in domain_ids}):
            subsets['stratum/'+s] = [u for u in domain_ids if cards[u]['stratum'] == s]
        result[domain] = {}
        for s,ids in subsets.items():
            table = {}
            for t in tracks:
                values = {(u,a):native(cards[u],allrows[u,a],t) for u in ids for a in arms}
                common = [u for u in ids if all(values[u,a] is not None for a in arms)]
                fields = set().union(*(v.keys() for v in values.values() if v is not None))
                field_sums = {}
                for f in sorted(fields):
                    valid = [u for u in common if all(f in values[u,a] for a in arms)]
                    field_sums[f] = {'valid_tasks':len(valid),'sums':{a:sum(values[u,a][f] for u in valid) for a in arms}}
                table[t] = {'assigned':len(ids),'common_tasks':len(common),'common_groups':len({cards[u]['group'] for u in common}),
                            'missing_by_method':{a:sum(values[u,a] is None for u in ids) for a in arms},
                            'matched_fields':field_sums}
                bounds = {}
                fields_to_bound = ('primary','MR','completeness') if domain=='BenchPreS' else ('primary',)
                for a in KINDS:
                    envelopes = {k:[0,0] for k in fields_to_bound}
                    groups = defaultdict(int)
                    for u in ids:
                        left,right = values[u,a],values[u,GENERAL]
                        if left is not None and right is not None:
                            groups[cards[u]['group']] += left['primary']-right['primary']
                        decision = choices[u,a]
                        if decision['action']=='KEEP' or decision.get('grade_origin')=='same_task_same_baseline_delivery':
                            continue
                        for field in fields_to_bound:
                            floor=1 if field=='completeness' else 0
                            if domain=='BenchPreS':
                                observed=right or left or {}
                                maximum = {'completeness':5,'primary':observed.get('positions',5),
                                           'MR':observed.get('MR_denominator',5)}[field]
                            else:
                                maximum = cards[u]['positions'] if domain=='RPEval' else 1
                            envelopes[field][0] += (left[field] if left else floor) - (right[field] if right else maximum)
                            envelopes[field][1] += (left[field] if left else maximum) - (right[field] if right else floor)
                    bounds[a] = {'all_assigned_delta':envelopes,'paired_group_signs':
                                 Counter('win' if x>0 else 'loss' if x<0 else 'tie' for x in groups.values())}
                table[t]['vs_general_one'] = bounds
            result[domain][s] = table
    return dict(freeze=sha(pin),benchmarks=result,
                decisions={a:{d:Counter(choices[u,a]['action'] for u,c in cards.items() if c['domain']==d)
                          for d in TRACKS} for a in KINDS},
                estimator_statuses={a:Counter(v['estimator_status'] for (u,k),v in choices.items() if k==a) for a in KINDS},
                new_physical_cost={s:usage([r for r in done['ledger'] if r['unit']['stage']==s]) for s in pin['limits']},
                first_draw_allocation=done['dispatch'],
                archived_logical={s:sum(bool(p) for u,a,h,p in rs) for s,rs in done['plans'].items()})


def policy_cost(bundle,done):
    """Charge the realized path once per invocation; retain true shared draws separately."""
    pin,cards,base,inputs,_,_,_ = bundle
    old = read(BASE/'private/SETTLED.json')
    physical = by_physical(BASE,old)
    base_paths = {(stage,u):physical[stage,du,da] for stage in ('PacketPreparation','PacketWriter')
                  for u,a,du,da,h in old['physical_origins'][stage] if a == GENERAL}
    controls = {}
    for u,c in cards.items():
        origin = (REPO/c['controls_origin']).parents[1]
        for name,role in (('Plan','ExtensionPlan'),('Router','ExtensionRoute')):
            request = control_source.jobs_for(c,role)
            root,stage = origin,role
            if origin.name == 'generalist_compute_control_v1':
                root,stage = ROOT/'shared_task_expert_v1',('SharedPlan' if name == 'Plan' else 'MemoryRoute')
            p, = control_source.control_paths(root,stage)[sha(request)]
            receipt(str(p),request,pin['service'])
            controls[u,name] = str(p.relative_to(REPO))
    actions = {(u,a):v['action'] for u,a,v in done['choices']}
    binds = {(s,u,a):p for s,rs in done['bindings'].items() for u,a,h,p in rs}
    @lru_cache(maxsize=None)
    def record(p):
        r = read(REPO/p)
        require(r['reference_config_sha256'] == pin['service'], 'Unmatched cost receipt')
        return r
    def total(paths):
        def measure(paths):
            stats = usage([record(p) for p in paths])
            stats['calls'] = stats.pop('physical')
            return stats
        return {'logical':measure(paths),'distinct_physical':measure(sorted(set(paths)))}
    cost,union = {},[]
    for a in (GENERAL,*KINDS):
        parts = defaultdict(list)
        for u in cards:
            for name in ('Plan','Router'):
                parts[name].append(controls[u,name])
            if ('PacketPreparation',u) in base_paths:
                parts['Preparation'].append(base_paths['PacketPreparation',u])
            action = 'KEEP' if a == GENERAL else actions[u,a]
            if (RANK,u,a) in binds: parts['Estimator'].append(binds[RANK,u,a])
            if action == 'KEEP': parts['Writer'].append(base_paths['PacketWriter',u])
            if action == 'CLOSE': parts['Writer'].append(binds[WRITER,u,a])
        paths = [p for ps in parts.values() for p in ps]
        cost[a] = {'inference':total(paths),'components':{k:total(ps) for k,ps in parts.items()}}
        union.extend(paths)
    return {'methods':cost,'inference_union':total(union),
            'grading_closed_changed_deliveries':total([p for (s,u,a),p in binds.items() if s in GRADES]),
            'interpretation':'Evaluation-only costs here cover changed CLOSE deliveries; unchanged scores inherit. Missing estimator outcomes incur their attempted cost but no writer. Unknown usage remains missing.'}


def smoke(bundle):
    task_map = bundle[3]
    class Fixture:
        def stage(self,stage,jobs,score=False):
            out = {}
            for i,((u,a),w) in enumerate(jobs.items()):
                if stage == RANK:
                    order = 'CAB' if a == 'IPE' else 'ABC'
                    value = {'rankings':[{'memory_id':m.memory_id,'order':order} for m in task_map[u][0].memories]}
                    answer = '{}' if i == 0 else json.dumps(value)
                elif stage == WRITER: answer = 'Offline synthetic delivery.'
                else: answer = None
                out[u,a] = {'answer':answer,'status':'OK' if answer else 'FIXTURE_FAILURE','request_sha256':sha(w)}
            return out
    data = execute(bundle,Fixture())
    seen = Counter(v['action'] for _,_,v in data['choices'])
    require(seen['MISSING'] == 1 and seen['CLOSE'] and seen['KEEP'] and len(data['rows'])==432,
            'Synthetic admission, retention or failure changed')
    evaluate(bundle,{**data,'dispatch':{},'plans':{},'ledger':[]})

    # Exercise the actual archived estimator, closure, native grade and sharing paths.
    # Only the missing estimator responses are synthetic, and no model is contacted.
    class Local:
        def __init__(self):
            self.live,self.ledger,self.origins=True,[],{}
        def stage(self,stage,jobs,score=False):
            require(not jobs or stage == RANK,'Unexpected uncached downstream calls in frozen smoke roster')
            self.origins[stage]=[]
            for (u,a),w in jobs.items():
                unit = dict(root_id=u,method=a,stage=stage,replicate=0,protocol_sha256='fixture')
                self.ledger.append({'unit':unit})
                self.origins[stage].append([u,a,u,a,sha(w)])
            return Fixture().stage(stage,jobs,score)
    with tempfile.TemporaryDirectory() as tmp:
        with patch.dict(globals(),PRIVATE=Path(tmp)):
            realistic = Stages(bundle[0],Local(),bundle[-1])
            material = execute(bundle,realistic)
            require(all(len(realistic.plans[k])==len(realistic.bindings[k]) for k in bundle[0]['limits']),
                    'Logical cost bindings incomplete')
            evaluate(bundle,{**material,'dispatch':{},'plans':realistic.plans,'ledger':[]})


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=('check','smoke','freeze','run','read'))
    cli.add_argument('--registration')
    args = cli.parse_args()
    os.umask(0o077)
    if args.action != 'run': sys.addaudithook(offline)
    else: require(REG.exists() and args.registration == read(REG)['freeze'],'Exact registered release required')
    PRIVATE.mkdir(mode=0o700,parents=True,exist_ok=True)
    with ext.PROBE.runner_lock(RUN/'runner.lock'):
        bundle = collect()
        pin = bundle[0]
        reg = registration(pin)
        if args.action == 'freeze':
            ext.PROBE.freeze(PIN,pin)
            ext.PROBE.freeze(REG,reg)
        if PIN.exists() or REG.exists():
            require(read(PIN) == pin and read(REG) == reg,'Registered experiment changed')
        if args.action == 'smoke': smoke(bundle)
        if args.action == 'run' and not SETTLED.exists():
            with physical_engine(pin,True) as engine:
                stages = Stages(pin,engine,bundle[-1])
                trial = execute(bundle,stages)
                ext.PROBE.freeze(SETTLED,{**trial,'freeze':sha(pin),'plans':stages.plans,
                                         'ledger':engine.ledger,'dispatch':engine.stats,'bindings':stages.bindings})
        if args.action in ('read','run'):
            require(SETTLED.exists() and PIN.exists(),'No settled trial for offline read')
            with physical_engine(pin,False) as engine:
                stages = Stages(pin,engine,bundle[-1])
                trial = execute(bundle,stages)
                checked = {**trial,'freeze':sha(pin),'plans':stages.plans,'ledger':engine.ledger,'dispatch':engine.stats,'bindings':stages.bindings}
                require(read(SETTLED) == checked,'Replayed terminal results changed')
                out = evaluate(bundle,checked)
                out['policy_cost'] = policy_cost(bundle,checked)
                if args.action == 'run': ext.PROBE.freeze(HERE/'OUTCOMES.json',out)
                require(out == read(HERE/'OUTCOMES.json'),'Public settlement changed')
        print(json.dumps(reg,sort_keys=True))


if __name__ == '__main__':
    main()
