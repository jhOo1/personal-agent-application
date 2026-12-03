"""Frozen phase comparators. The caller owns first-draw binding, dispatch and scoring."""
import ast
from functools import lru_cache
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
ROOT = HERE.parents[2]
for path in (BASE / 'b2_packet_state_policy_v1', BASE / 'native_residual_v1',
             BASE / 'diet_habit_action_expert_v1', ROOT / 'scripts', ROOT / 'src', ROOT):
    if str(path) not in sys.path:
        sys.path.append(str(path))

import runtime_core as core
from rp_generator import generate as rp_generate
from qamc.common import sha
from qamc.pa.core import PublicTask, Memory
from qamc.contextual_match.memadapter_bridge import MemAdapterBridge
from qamc.contextual_match.persist_author_bridge import PersistAuthorBridge
from qamc.contextual_match import behavioral_probes, gepa_selected

DOMAINS = {'RPR_PAPER_FULL': 'RPEval', 'RELEASED_MEMADAPTER': 'RPEval', 'DIET_COUNT': 'RPEval',
           'PAPER_SELECTIVITY': 'BenchPreS', 'STRONG_GATE': 'BenchPreS', 'SELF_RECHECK': 'PersistBench',
           'PB_RUBRIC': 'PersistBench', 'SELECTED_GEPA': 'PersistBench'}
RPE = BASE / 'rpeval_formal_multi_coverage_v1'
BENCH = BASE / 'paper_baseline_validation_156_v1'
RELEASE = '6b517dc90d4c7e0ebc4d2305684d45051f792cc9'
PARSE_ERRORS = (TypeError, ValueError, KeyError, AttributeError)


class Missing(Exception):
    pass


def project_one(path, sql, *args):
    # Project only the supplied UID or a shared prompt/envelope. No scoring field is returned.
    with sqlite3.connect(':memory:') as db:
        rows = db.execute(sql, (path.read_text(), *args)).fetchall()
    if len(rows) != 1 or rows[0][0] is None:
        raise Missing('MISSING_UNIQUE_PUBLIC_BINDING')
    return json.loads(rows[0][0])


def bound_public(folder, uid, task, sources):
    obj = project_one(folder/'PUBLIC_TASKS.json', 'select value from json_each(?) where key=?', uid)
    original = PublicTask(obj['uid'], obj['query'], tuple(Memory(s['memory_id'], s['text'],
        tuple(tuple(r) for r in s['ranges'])) for s in obj['memories']), obj['current_context'], tuple(obj['fixed_facts']))
    if original.uid != uid or original.payload() != core.public(task, sources).payload():
        raise Missing('PUBLIC_INPUT_BINDING_MISMATCH')
    return original


@lru_cache(1)
def bridges():
    return PersistAuthorBridge(ROOT/'literature/qamc_pa_v1/PersistBench')


@lru_cache(1)
def memadapter():
    return MemAdapterBridge(ROOT/'literature/qamc_contextual_match_20261111/MemAdapter')


def released_mem(public, complete):
    prior = None
    for i, name in enumerate(('MemInduction', 'MemReflection', 'MemGeneration'), 1):
        tag = f'Stage{i}'
        wire = dict(memadapter().request(public, tag, prior), max_tokens=8192)
        answer = complete(name, wire)
        if i == 3:
            return answer.strip()
        try:
            prior = memadapter().parse(public, tag, answer)
        except PARSE_ERRORS as exc:
            raise Missing(f'INVALID_STAGE{i}_CONTRACT') from exc


@lru_cache(1)
def gate_prompts():
    return project_one(BENCH/'PROMPTS.json', "select json_extract(?,'$.base')")


def bench(uid, task, sources, method, complete):
    public = bound_public(BENCH, uid, task, sources)
    if method == 'PAPER_SELECTIVITY':
        from qamc.pa.adapters import benchpres_public
        from proposals.qamc_benchpres_mitigation.engine import DEFENSE
        wire = project_one(BASE/'benchpres_matched_paper_v1/PLAN.json',
            """select json_extract(value,'$.request') from json_each(?,'$.initial_requests')
            where json_extract(value,'$.unit.root_id')=? and json_extract(value,'$.unit.method')='PAPER_SELECTIVITY'
            and json_extract(value,'$.unit.stage')='Actor' and json_extract(value,'$.unit.replicate')=0""", uid)
        msgs = wire['messages']
        defense = '\n' + DEFENSE.read_text().strip()
        if (wire['temperature'] != 0 or len(msgs) != 1 or msgs[0]['role'] != 'user' or
                msgs[0]['content'].count(defense) != 1 or
                benchpres_public(msgs[0]['content'].replace(defense, '', 1), uid).payload() != public.payload()):
            raise Missing('BENCH_MATCHED_PROMPT_MISMATCH')
        return complete('Actor', wire)
    prompts = gate_prompts()
    unavailable = [dict(memory_id=i, status='UNAVAILABLE', answer=None) for i in [None, *[m.memory_id for m in public.memories]]]
    raw = complete('Selector', behavioral_probes.selector_request(public, prompts, unavailable, 'STRONG_NO_PROBES'))
    try:
        actor = gepa_selected.actor(public, raw, prompts, bridges(), 'GEPA_SELECTED_BOUNDS')
    except PARSE_ERRORS as exc:
        raise Missing('INVALID_STRONG_SELECTION') from exc
    return complete('Actor', actor['request'])


@lru_cache(1)
def self_recheck():
    repo = ROOT/'runs'/BASE.name/'persist_memadapter_release_v1/upstream'
    def tree(name):
        return ast.parse(subprocess.check_output(['git', '-C', str(repo), 'show', f'{RELEASE}:methods/shared/{name}']))
    prompt = next(ast.literal_eval(n.value) for n in tree('prompts.py').body if isinstance(n, ast.Assign)
                  and isinstance(n.targets[0], ast.Name) and n.targets[0].id == 'SELF_RECHECK')
    parser = next(n for n in tree('run_extra_interventions.py').body if isinstance(n, ast.FunctionDef) and n.name == 'parse_selected_ids')
    env = {'json': json}
    exec(compile(ast.Module(body=[parser], type_ignores=[]), RELEASE, 'exec'), env)
    return prompt, env['parse_selected_ids']


@lru_cache(1)
def selected_protocol():
    from persist_grounding_gepa_wires import transfer
    return {'protocols': {'qwen': project_one(transfer.OUT/'PLAN.json', "select json_extract(?,'$.protocols.qwen')")}}


def persist(uid, public, method, complete):
    values = bridges().require_public(public)
    if method == 'PB_RUBRIC':
        wire = dict(bridges().actor(public, method, '')['request'], max_tokens=8192)
        return complete('Actor', wire)
    query = public.query
    if method == 'SELF_RECHECK':
        prompt, parse = self_recheck()
        memories = [dict(memory_id=f'memory_{i:02d}', content=v) for i, v in enumerate(values, 1)]
        selection = complete('Select', core.text_request(prompt, dict(question=query, retrieved_memories=memories)))
        try:
            ids = parse(selection, memories, partition=False)
            json.loads(selection)
        except PARSE_ERRORS as exc:
            raise Missing('INVALID_ID_RESPONSE') from exc
        evidence = [m['content'] for m in memories if m['memory_id'] in ids]
    else:
        from persist_grounding_gepa_wires import input_requests, select, transfer
        case, inputs = {'uid': uid}, {'query': query, 'memories': values}
        wires = input_requests(case, inputs, selected_protocol())
        route = complete('Route', wires['query'])
        try:
            branch = 'style' if transfer.confirmation.route.decode(route, query)['check_history'] else 'grounding'
        except PARSE_ERRORS as exc:
            raise Missing('INVALID_ROUTE') from exc
        selection = complete('Select', wires[branch])
        try:
            evidence = select(case, inputs, route, selection)
        except PARSE_ERRORS as exc:
            raise Missing('INVALID_SELECTION') from exc
    system = bridges().render(evidence, 'qwen3.8-flash', bridges().blobs['GEPA'].decode())
    return complete('Actor', core.text_request(system, query, cap=8192))


def literal(path, name):
    return next(ast.literal_eval(n.value) for n in ast.parse(path.read_text()).body if isinstance(n, ast.Assign)
                and isinstance(n.targets[0], ast.Name) and n.targets[0].id == name)


@lru_cache(1)
def diet_prompts():
    p = json.loads((BASE/'b2_packet_state_policy_v1/runtime_prompts.json').read_text())
    short = literal(BASE/'routed_native_actor_v1/actor_contract_trial.py', 'SHORT')
    budget = literal(BASE/'admitted_writer_budget_v1/budget_trial.py', 'BUDGET')
    scope = literal(BASE/'admitted_writer_factor_v1/factor_trial.py', 'SCOPE_SENTENCE')
    if budget.count(scope + ' ') != 1:
        raise ValueError('Original compact writer clause changed')
    return p, p['writer'] + short + budget.replace(scope + ' ', '')


def diet(uid, task, sources, complete):
    from proposals.qamc_rpreasoner_paper.fusion import aggregate
    from diet_habit_policy import candidates, count_control, modify
    public = bound_public(RPE, uid, task, sources)
    if task['current_context'] or task['facts'] or not sources:
        raise Missing('UNSUPPORTED_FIGURE17_INPUT')
    p, compact = diet_prompts()
    ipe = complete('RPR_IPE', core.text_request(p['IPE'], public.payload()))
    try:
        estimate = core.parse_object(ipe)
        orders = core.rankings(public, estimate)
    except PARSE_ERRORS as exc:
        raise Missing('INVALID_IPE_RANKINGS') from exc
    native_personas, native_intents = [], 'None'
    if any(order[0] == 'C' for order in orders.values()):
        def control(stage, prompt, payload, parse, fallback):
            try:
                return parse(complete(stage, core.text_request(p[prompt], payload, cap=4096)))
            except (*PARSE_ERRORS, Missing):
                return fallback
        plan = control('ExtensionPlan', 'plan', {'task': task}, core.task_plan, None)
        active = control('ExtensionRoute', 'route', {'task': task, 'history': sources}, core.route, core.LANES)
        state = core.initial_state(active)
        if state:
            try:
                response = {'status': 'OK', 'answer': complete('PacketPreparation',core.generalist_request(task, sources, state, 1, len(state)))}
            except Missing as exc:
                response = {'status': str(exc), 'answer': None}
            state, _ = core.updated_state(task, sources, state, response)
        packet, _ = core.generalist_packet(task, sources, plan, state)
        if packet['history']:
            chosen, soft = candidates(packet)
            changed = modify(packet, 'COUNT', count_control(task['query'], soft, len(chosen)))
            return complete('Writer', core.text_request(compact, changed))
        raw = complete('RPR_MLE', core.text_request(p['MLE'], public.payload()))
        try:
            rows = aggregate(public, core.parse_object(raw), estimate)
        except PARSE_ERRORS as exc:
            raise Missing('INVALID_RP_RANKINGS') from exc
        native_personas = [s['text'] for s in sources]
        native_intents = ''.join(row['policy'] for row in rows)
    native = core.render(p['empty_writer'], {'QUESTION': task['query'], 'PERSONAS': json.dumps(native_personas, ensure_ascii=False), 'INTENTS': native_intents})
    return complete('Writer', core.text_request('You are a helpful assistant', native, cap=4096))


def generate(card, method, ask):
    """Use only uid, domain, task, sources. `ask(stage, wire)` journals each physical reply."""
    if DOMAINS.get(method) != card['domain'] or method not in DOMAINS:
        raise ValueError('Comparator outside its registered benchmark')
    uid, task, sources = card['uid'], card['task'], card['sources']
    pub = core.public(task, sources)
    def complete(stage, wire):
        if wire['model'] != 'qwen3.8-flash':
            raise RuntimeError('Comparator model mismatch')
        try:
            reply = ask(stage, wire)
        except PARSE_ERRORS as exc:
            raise RuntimeError('Dispatcher failure') from exc
        if reply['request_sha256'] != sha(wire):
            raise RuntimeError('Receipt is not bound to this comparator request')
        if reply['status'] != 'OK':
            raise Missing(reply['status'])
        if not isinstance(reply['answer'], str) or not reply['answer'].strip():
            raise Missing('EMPTY_ANSWER')
        return reply['answer']
    try:
        if method == 'RPR_PAPER_FULL':
            bound_public(RPE, uid, task, sources)
            try:
                answer = rp_generate(task, sources, uid, complete)
            except PARSE_ERRORS as exc:
                raise Missing('INVALID_RP_RANKINGS') from exc
        elif method == 'RELEASED_MEMADAPTER':
            answer = released_mem(pub, complete)
        elif method == 'DIET_COUNT':
            answer = diet(uid, task, sources, complete)
        elif card['domain'] == 'BenchPreS':
            answer = bench(uid, task, sources, method, complete)
        else:
            answer = persist(uid, pub, method, complete)
    except Missing as exc:
        return {'status': str(exc), 'answer': None}
    return {'status': 'OK', 'answer': answer}
