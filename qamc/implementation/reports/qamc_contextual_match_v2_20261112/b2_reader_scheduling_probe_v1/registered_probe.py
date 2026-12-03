"""Fresh, paired reader-stage timing on frozen, previously exposed real requests."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import statistics
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'b2_full_release_evaluation_v1'))
from run_full import (DispatchControl, MODEL, REPO, RUNS, UsageObservableSampler, frozen, read,
                      runner_lock, sampling_key, sha)
sys.path.insert(0, str(HERE.parent / 'b2_demand_driven_readers_v1'))
import readers

PRIVATE = RUNS / HERE.name / 'private'
PIN = PRIVATE / 'pin.json'
REG = HERE / 'REGISTRATION.json'
STAGES = ('IPE', 'MLE')
MODES = ('PARALLEL', 'IPE_FIRST')


def check(condition, message):
    if not condition:
        raise ValueError(message)


def vote(task, history, receipt, answer):
    if receipt['status'] != 'OK':
        return 'MISSING'
    try:
        ranks = readers.core.rankings(readers.core.public(task, history), readers.core.parse_object(answer))
    except (KeyError, TypeError, ValueError, AttributeError):
        return 'MISSING'
    return 'ACCEPT' if any(s.startswith('C') for s in ranks.values()) else 'REJECT'


def inventory():
    folder = RUNS / 'b2_typical_unrun_v1/private'
    panel = read(folder / 'panel.json')
    parent = read(HERE.parent / 'b2_typical_unrun_v1/REGISTRATION.json')
    service = parent['service']
    check(len(panel['uids']) == 34 and sha(panel) == parent['panel_sha256'], 'Wrong typical panel')
    typical = Counter()
    for u in panel['uids']:
        item = read(folder / 'deliveries' / (sha(['CONSENSUS_EMPTY_NATIVE', u, 1]) + '.json'))
        check(item['registration'] == sha(parent) and item['uid'] == u, 'Wrong typical delivery')
        if item['domain'] == 'RPEval':
            typical['tasks'] += 1
            typical['dual_reader'] += set(STAGES) <= item['stages'].keys()
    check(typical['tasks'] == 12 and not typical['dual_reader'], 'Update selection for changed typical coverage')
    cache = read(RUNS / 'b2_full_release_evaluation_v1/private/candidate_cache.json')
    prior = read(HERE.parent / 'b2_full_release_evaluation_v1/REGISTRATION.json')
    roster = read(RUNS / 'b2_closed_writer_regression_v1/private/TRIAL_FROZEN.json')
    check(sha(cache) == prior['development_cache'] and sha(roster) ==
          read(HERE.parent / 'b2_closed_writer_regression_v1/REGISTRATION.json')['freeze'] and
          len(cache) == 216 and set(cache) == roster['cards'].keys() and prior['service'] == service,
          'Wrong development archive or service')
    eligible = []
    for u, item in cache.items():
        if item['domain'] != 'RPEval':
            continue
        paths = item['draws']['1']
        if not {*STAGES, 'Writer'} <= paths.keys() or read(REPO / paths['Writer'])['status'] != 'OK':
            continue
        route = json.loads(read((REPO / paths['ExtensionRoute']).with_name('request.json'))['messages'][1]['content'])
        task, history = route['task'], route['history']
        check(sha([task, history]) == item['input'], 'Historical input changed')
        draws = {}
        decisions = {}
        for s in STAGES:
            rp = REPO / paths[s]
            rec = read(rp)
            wire = read(rp.with_name('request.json'))
            expected = readers.core.text_request(readers.PROMPTS[s], readers.core.public(task, history).payload())
            check(wire == expected and sha(wire) == rec['request_sha256'] and rec['reference_config_sha256'] == service
                  and wire['model'] == MODEL, 'Invalid historical reader wire')
            draws[s] = wire
            decisions[s] = vote(task, history, rec, read(rp.with_name('response.json'))['answer']) if rec['status'] == 'OK' else 'MISSING'
        if 'MISSING' not in decisions.values():
            eligible.append(dict(uid=u, group=roster['cards'][u]['group'], task=task, history=history,
                                 wires=draws, old=decisions, input=item['input']))
    order = sorted(eligible, key=lambda r: sha([HERE.name, r['uid']]))
    picked, groups = [], set()
    for repeat in range(2):
        for j, aim in enumerate(('ACCEPT', 'REJECT')):
            r = next((d for d in order if d['old']['IPE'] == aim and d['group'] not in groups), None)
            if r:
                groups.add(r['group'])
                picked.append({**r, 'order': MODES if (repeat+j)%2 == 0 else MODES[::-1]})
    check(len(picked) == 4 and len(groups) == 4, 'Insufficient source-group coverage')
    return {'service':service, 'typical':dict(typical), 'eligible':dict(Counter(r['old']['IPE'] for r in eligible)),
            'picked':picked, 'implementation':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'protocol':hashlib.sha256((HERE/'PROTOCOL.md').read_bytes()).hexdigest()}


def registration(p):
    return {'freeze':sha(p), 'source':'216 exposed development', 'typical_rpe':p['typical'],
            'eligible_historical_ipe':p['eligible'], 'max_new_calls':4*len(p['picked']), 'retries':0,
            'model':MODEL, 'spacing_seconds':3.1, 'distinct_groups':len({r['group'] for r in p['picked']}),
            'cases':[{'slot':i, 'identity_commitment':sha([HERE.name,r['uid'],r['group']]), 'old':r['old'],
                      'order':list(r['order']), 'wire_sha256':{s:sha(w) for s,w in r['wires'].items()}}
                     for i,r in enumerate(p['picked'],1)]}


def manifest(pin):
    first = pin['picked'][0]['wires']
    stages = {s:{k:first[s][k] for k in ('temperature','max_tokens')} for s in STAGES}
    protocol = {'study':HERE.name,'freeze':sha(pin),'model':MODEL,'concurrency':2,'spacing_seconds':3.1,
                'automatic_retries':0,'stages':stages}
    units = {(r['uid'], m, s): {'protocol_sha256':sha(protocol), 'root_id':r['uid'], 'method':m, 'stage':s,
                                'replicate':1} for r in pin['picked'] for m in MODES for s in STAGES}
    body = {'protocol':protocol, 'units':[{'unit':units[r['uid'],m,s], 'request':r['wires'][s]}
             for r in pin['picked'] for m in MODES for s in STAGES]}
    return units, body


def call(sampler, unit, r, epoch):
    stage = unit['stage']
    wire = r['wires'][stage]
    path = sampler.root / 'visible' / sampling_key(unit) / 'record.json'
    check(not path.exists(), 'Timing requires a fresh physical draw')
    try:
        sampler.perform(unit, wire)
    except RuntimeError:
        if not path.is_file() or read(path)['status'] == 'PENDING_DELIVERY_UNKNOWN':
            raise
    rec = read(path)
    check(rec['unit'] == unit and rec['request_sha256'] == sha(wire) and rec['automatic_retries'] == 0 and
          rec['reference_config_sha256'] == sampler.reference_sha, 'Live receipt mismatch')
    answer = read(path.with_name('response.json'))['answer'] if rec['status'] == 'OK' else None
    decision = vote(r['task'], r['history'], rec, answer)
    return {'vote':decision, 'status':rec['status'], 'elapsed_to_vote':time.monotonic()-epoch,
            'receipt':str(path.relative_to(REPO))}


def execute(pin):
    units, body = manifest(pin)
    gate = RUNS / 'b2_candidate_persist_fr3_v1/private/transport/dispatch.sqlite'
    check(gate.is_file(), 'Shared dispatch gate missing')
    sampler = UsageObservableSampler(PRIVATE/'transport', body)
    try:
        check(sampler.reference_sha == pin['service'], 'Service configuration drift')
        sampler.control.close()
        sampler.control = DispatchControl(gate, 3.1)
        with ThreadPoolExecutor(max_workers=2) as pool:
            for i,r in enumerate(pin['picked'],1):
                for m in r['order']:
                    output = PRIVATE / f'block-{i}-{m}.json'
                    if output.exists():
                        continue
                    start = time.monotonic()
                    if m == 'PARALLEL':
                        futures = {s:pool.submit(call,sampler,units[r['uid'],m,s],r,start) for s in STAGES}
                        seen = {s:f.result() for s,f in futures.items()}
                    else:
                        seen = {'IPE':call(sampler,units[r['uid'],m,'IPE'],r,start)}
                        if seen['IPE']['vote'] == 'REJECT':
                            seen['MLE'] = call(sampler,units[r['uid'],m,'MLE'],r,start)
                    votes = {x['vote'] for x in seen.values()}
                    action = 'MISSING' if 'MISSING' in votes else 'KEEP' if 'ACCEPT' in votes else 'CLOSE'
                    elapsed = time.monotonic()-start
                    frozen(output, {'freeze':sha(pin),'slot':i,'mode':m,'action':action,'elapsed':elapsed,'calls':seen})
                    print(f'Completed slot {i} {m}',flush=True)
    finally:
        sampler.close()


def results(pin):
    units, _ = manifest(pin)
    slots=[]
    for i,r in enumerate(pin['picked'],1):
        modes = {}
        for m in r['order']:
            b=read(PRIVATE/f'block-{i}-{m}.json')
            check((b['freeze'],b['slot'],b['mode'])==(sha(pin),i,m), 'Incomplete block')
            calls={}
            intervals=[]
            for s, x in b['calls'].items():
                path=REPO/x['receipt']
                rec=read(path)
                check(rec['unit']==units[r['uid'],m,s] and read(path.with_name('request.json'))==r['wires'][s]
                      and rec['reference_config_sha256']==pin['service'] and rec['automatic_retries']==0,'Aliased draw')
                answer=read(path.with_name('response.json'))['answer'] if rec['status']=='OK' else None
                check(vote(r['task'],r['history'],rec,answer)==x['vote'] and rec['status']==x['status'],'Decision changed')
                calls[s]={'vote':x['vote'],'transport':x['status'],'seconds_to_parsed_vote':round(x['elapsed_to_vote'],3),
                          'service_seconds':rec['elapsed_seconds'],'usage':{k:(rec.get('usage') or {}).get(k)
                          for k in ('prompt_tokens','completion_tokens','total_tokens')}}
                intervals.append((rec['started_unix'],rec['started_unix']+rec['elapsed_seconds']))
            votes={v['vote'] for v in calls.values()}
            check(set(calls)==(set(STAGES) if m=='PARALLEL' or calls['IPE']['vote']=='REJECT' else {'IPE'})
                  and b['action']==('MISSING' if 'MISSING' in votes else 'KEEP' if 'ACCEPT' in votes else 'CLOSE'),
                  'Wrong conditional schedule or action')
            overlap=max(0,min(t[1] for t in intervals)-max(t[0] for t in intervals)) if len(calls)==2 else 0
            modes[m]={'elapsed_seconds':round(b['elapsed'],3),'action':b['action'],'calls':calls,'overlap_seconds':round(overlap,3)}
            if m=='PARALLEL':
                accept=[v['seconds_to_parsed_vote'] for v in calls.values() if v['vote']=='ACCEPT']
                modes[m]['hypothetical_earliest_accept_or_all_seconds']=min(accept) if accept else max(v['seconds_to_parsed_vote'] for v in calls.values())
                modes[m]['hypothetical_action']='KEEP' if accept else b['action']
        slots.append({'slot':i,'historic':r['old'],'mode_order':r['order'],'modes':modes,
                      'paired_action_equal':modes['PARALLEL']['action']==modes['IPE_FIRST']['action'],
                      'paired_votes_equal':{s:modes['PARALLEL']['calls'][s]['vote']==v['vote']
                                            for s,v in modes['IPE_FIRST']['calls'].items()}})
    totals={}
    for m in MODES:
        cases=[s['modes'][m] for s in slots]
        calls=[v for c in cases for v in c['calls'].values()]
        totals[m]={'calls':len(calls),'missing_decisions':sum(c['action']=='MISSING' for c in cases),
                   'usage_complete':sum(v['usage']['total_tokens'] is not None for v in calls),
                   'known_tokens':sum(v['usage']['total_tokens'] or 0 for v in calls),
                   'elapsed_sum':round(sum(c['elapsed_seconds'] for c in cases),3),
                   'median_seconds':round(statistics.median(c['elapsed_seconds'] for c in cases),3)}
    check(sum(z['calls'] for z in totals.values())==len(list((PRIVATE/'transport/visible').glob('*/record.json'))),
          'Unexpected additional physical request')
    return {'freeze':sha(pin),'slots':slots,'totals':totals,'retries':0,'new_writer_or_grader_calls':0}


def markdown(rep):
    p,q=(rep['totals'][m] for m in MODES)
    same=sum(s['paired_action_equal'] for s in rep['slots'])
    lines=['# RPEval 真实读器调度对照','',
           f"4 个不同来源各运行两次。并行双读实际发 {p['calls']} 次，IPE 优先发 {q['calls']} 次；"
           f"各自的读器阶段时长合计为 {p['elapsed_sum']:.1f}、{q['elapsed_sum']:.1f} 秒，中位数为 {p['median_seconds']:.1f}、{q['median_seconds']:.1f} 秒。"
           f"两臂裁决相同 {same}/4，缺失分别为 {p['missing_decisions']} 和 {q['missing_decisions']}。",'',
           '典型 34 题中 12 道 RPEval 均未触发候选双读，因此按登记改取既有 216 题开发集的 RPEval。'
           '历史 IPE 接受与未接受各取两根，冻结后两臂分别独立新抽。各任务交替先发哪种模式，每次只运行一个模式，两臂共用全局间隔与冷却。','',
           '| 来源 | 历史 IPE | 模式次序 | 并行两票及裁决 | IPE 优先两票及裁决 | 并行 / 顺序秒 | 并行重叠秒 | 并行最早可裁决秒（推算） |',
           '| --- | --- | --- | --- | --- | ---: | ---: | ---: |']
    for row in rep['slots']:
        a,b=(row['modes'][m] for m in MODES)
        def votes(z):
            return '/'.join(z['calls'].get(s,{}).get('vote','跳过') for s in STAGES)+' → '+z['action']
        lines.append(f"| {row['slot']} | {row['historic']['IPE']} | {' → '.join(row['mode_order'])} | {votes(a)} | {votes(b)} | "
                     f"{a['elapsed_seconds']:.2f} / {b['elapsed_seconds']:.2f} | {a['overlap_seconds']:.2f} | "
                     f"{a['hypothetical_earliest_accept_or_all_seconds']:.2f} |")
    lines+=['',f"并行的已知总用量为 {p['known_tokens']} tokens（{p['usage_complete']}/{p['calls']} 次可见）；"
            f"顺序为 {q['known_tokens']}（{q['usage_complete']}/{q['calls']} 次可见）。"
            '逐次输入、输出、总量、传输状态及配对投票一致性见 [RESULTS.json](RESULTS.json)。','',
            '并行重叠取两份物理回执请求区间的交集；模式时长从提交前到解析完成，包含共享队列等待。'
            '最后一列取第一份有效接受投票的就绪时间；无人接受则等两份结果。此推算仍支付两个请求，出现一份失败和一份接受时允许有效接受先行，'
            '实测并行臂在任何必要读器失败时返回缺失。顺序臂遇首位失败立即缺失。没有新写手或评委。'
            '四根的一次抽样只能描述这些读器阶段的观察，无法推断完整部署时延、自然接受率或答案质量。']
    return '\n'.join(lines)+'\n'


def main():
    os.umask(0o077)
    cli=argparse.ArgumentParser()
    cli.add_argument('action',choices=('freeze','run','report'))
    args=cli.parse_args()
    pin=inventory()
    reg=registration(pin)
    PRIVATE.mkdir(parents=True,exist_ok=True)
    with runner_lock(PRIVATE/'study.lock'):
        if args.action=='freeze':
            frozen(PIN,pin)
            frozen(REG,reg)
        check(read(PIN)==json.loads(json.dumps(pin)) and read(REG)==reg,'Different registration')
        if args.action=='run':
            execute(pin)
        if args.action in ('run','report'):
            out=results(pin)
            frozen(HERE/'RESULTS.json',out)
            path=HERE/'README.md'
            text=markdown(out)
            if path.exists():
                check(path.read_text()==text,'Markdown changed')
            else:
                path.write_text(text)
        print(reg['freeze'])

if __name__=='__main__':
    main()
