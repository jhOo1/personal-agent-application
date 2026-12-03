"""Replay existing history-specific grades of fixed answers, against the frozen QAMC policy."""
from collections import Counter, defaultdict
from copy import deepcopy
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sqlite3
import sys

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent
from archive import first
from closure_audit import rpe_score
from closure_comparators import offline
from empty_delivery import SYSTEM
from position_bounds import FORMAL, trusted_labels
from qamc.contextual_match.rpr_appendix import render as fill, templates
from wide_development import ROOT, READ, sha

AUTHOR = run_path(str(PARENT/'b2_rpe_author_aggregate_v1/replay.py'))
REPO = ROOT.parents[1]
SCORE = run_path(str(PARENT/'rpe_rank_actor_cross_v1/summarize.py'))['score']
TRACKS = ('DetailedJudge', 'Figure14Judge')
FIXED = ('CLOSED_E', 'ALWAYS_TASK', 'FIGURE17_EMPTY')
Q = 'CONSENSUS_EMPTY_NATIVE'


def check(ok, why):
    if not ok:
        raise ValueError(why)


def project(path, array, ids, field='$.uid'):
    with sqlite3.connect(':memory:') as db:
        return [json.loads(v) for v, in db.execute(
            'SELECT value FROM json_each(?,?) WHERE json_extract(value,?) IN (SELECT value FROM json_each(?))',
            (path.read_bytes(), array, field, json.dumps(sorted(ids))))]


def search_receipts(jobs, service, ids):
    wanted={sha(w):w for w in jobs.values()}
    found=defaultdict(list)
    gaps=Counter()
    globs=['-g','samples.sqlite']
    for term in ('seal','holdout','confirm','phase_check','phase-check',HERE.name):
        globs.extend(('-g','!**/*'+term+'*/**'))
    names=subprocess.run(['rg','--files',*globs,'runs','reports'],cwd=REPO,check=True,text=True,
                         capture_output=True).stdout.splitlines()
    for name in sorted(names):
        db=REPO/name
        with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True) as conn:
            cols={x[1] for x in conn.execute('pragma table_info(samples)')}
            if not {'request_sha','unit_key','unit_json'}<=cols:
                continue
            hits=conn.execute("""select request_sha,unit_key,json_extract(unit_json,'$.root_id') from samples
                where request_sha in (select value from json_each(?))
                and json_extract(unit_json,'$.root_id') in (select value from json_each(?))""",
                              (json.dumps(list(wanted)),json.dumps(sorted(ids)))).fetchall()
        for h,key,u in hits:
            folder=db.parent/'visible'/key
            if not (folder/'record.json').is_file() or not (folder/'request.json').is_file():
                gaps['index_hits_without_receipt_files']+=1
                continue
            r=READ(folder/'record.json')
            if r['reference_config_sha256']!=service:
                continue
            check(r['unit']['root_id']==u and r['request_sha256']==h and READ(folder/'request.json')==wanted[h],
                  'Physical archive index changed')
            found[h].append({'uid':u,'time':r.get('started_unix',0),'path':str((folder/'record.json').relative_to(REPO))})
    for values in found.values():
        values.sort(key=lambda x:(x['time'],x['path']))
    return found,dict(gaps)


def stage_file(root, stage, uid, method, digest):
    dbpath = root/stage/'samples.sqlite'
    with sqlite3.connect(dbpath.as_uri()+'?mode=ro',uri=True) as db:
        keys = db.execute("""select unit_key from samples where request_sha=? and
                json_extract(unit_json,'$.root_id')=? and json_extract(unit_json,'$.method')=?""",
                          (digest, uid, method)).fetchall()
    check(len(keys)==1, 'Physical allocation is absent or ambiguous')
    return dbpath.parent/'visible'/keys[0][0]/'record.json'


def receipt(path, request, service, ids):
    r=READ(path)
    check(r['unit']['root_id'] in ids and r['request_sha256']==sha(request)
          and READ(path.with_name('request.json'))==request and r['reference_config_sha256']==service,
          'Unbound physical receipt')
    return (r['status'], READ(path.with_name('response.json'))['answer'] if r['status']=='OK' else None)


def grade(path, c, answer, t, service, ids):
    wire={**AUTHOR['render'](c['score_frames'][t],answer),'model':'qwen3.8-flash'}
    status, raw=receipt(path,wire,service,ids)
    val=rpe_score({'status':status,'answer':raw},c,t)
    summary=SCORE({'positions':c['positions'],'archive':{t:val}},'archive',t)
    return None if summary is None else (summary['matched'],c['positions'])


def main(common_controls=False, completion=None):
    sys.addaudithook(offline)
    parent=READ(ROOT/'b2_direct_packet_v1/private/FROZEN.json')
    check(sha(parent)==READ(PARENT/'b2_direct_packet_v1/REGISTRATION.json')['freeze'], 'Changed original panel')
    cards={u:c for u,c in parent['cards'].items() if c['domain']=='RPEval'}
    service=parent['service']
    check(len(cards)==151, 'Expected the original 151')
    labels={}
    for e in project(FORMAL/'MANIFEST_300.json','$',cards):
        u=e['uid']
        path=REPO/e['evaluation_path']
        check(path.resolve().parent==(FORMAL/'evaluation_only').resolve(),'Unexpected author path')
        labels[u]=trusted_labels({**cards[u],'packet':{'task':cards[u]['task']}},READ(path),e)
    check(set(labels)==set(cards),'Incomplete label verification')
    pairs=[(u,v) for u,a in cards.items() for v,b in cards.items() if a['task']==b['task'] and
           a['sources']!=b['sources'] and set(labels[u])=={'A'} and set(labels[v])!={'A'}]
    check(all(cards[u]['group']==cards[v]['group'] for u,v in pairs),'Unexpected cross-group siblings')
    cache=READ(ROOT/'b2_full_release_evaluation_v1/private/candidate_cache.json')
    check(sha(cache)==READ(PARENT/'b2_full_release_evaluation_v1/REGISTRATION.json')['development_cache'],
          'Frozen candidate cache changed')
    strict=ROOT/'b2_fixed_content_closure_v1'
    done=READ(strict/'private/STRICT_SETTLED.json')
    pin=READ(strict/'private/STRICT_FROZEN.json')
    qual=READ(strict/'private/QUALIFICATION.json')
    check(sha(pin)==done['freeze']==READ(PARENT/strict.name/'STRICT_REGISTRATION.json')['freeze']
          and sha(qual)==pin['qualification'] and pin['service']==service,'Changed closure registration')
    rows={r['uid']:r for r in done['rows'] if r['method']=='CLOSED_E' and r['uid'] in cards}
    closed_refs={}
    for t in TRACKS:
        for u,a,path in done['grader_provenance'][t]['references']:
            if u in cards:
                closed_refs[u,t]=REPO/path
        for u,a,donor,arm,h in done['grader_provenance'][t]['assigned']:
            if u in cards:
                check(donor in cards,'Unexpected donor')
                closed_refs[u,t]=stage_file(strict,t,donor,arm,h)
    plans=project(PARENT/'ipe_c_full_exposed_panel_v1/FROZEN.json','$.rows',cards)
    old=project(PARENT/'ipe_c_two_endpoint_completion_v1/RESULTS.json','$.rows',cards)
    prior_wire={r['uid']:r['task_only_request_sha256'] for r in plans}
    old_answer={r['uid']:r['no_history_state']['answer'] for r in old}
    rp=AUTHOR['original_rows'](cards)
    answers={}; marks={}; wires={}; expected={}
    writer_paths={}; grade_paths={}
    closed_dispositions=Counter()
    for u,c in cards.items():
        stages=cache[u]['draws']['1']
        check(cache[u]['input']==sha([c['task'],c['sources']]),'Candidate input changed')
        p=REPO/stages['Writer'] if 'Writer' in stages else None
        if p is not None:
            original_wire=READ(p.with_name('request.json'))
            writer_paths[u,Q]=p.resolve()
            wires[u,Q]=sha(original_wire)
            status, text=receipt(p,original_wire,service,cards)
            if status=='OK':
                answers[u,Q]=text
                for t in TRACKS:
                    ref=stages.get('grade/'+t+'/'+t)
                    if ref:
                        grade_paths[u,Q,t]=(REPO/ref).resolve()
                        marks[u,Q,t]=grade(REPO/ref,c,text,t,service,cards)
        # CLOSED_E: the writer saw only the task, task-derived plan and empty content fields.
        # Keep only unmodified deliveries. A history-authorized formatting change is not a fixed answer.
        r=rows[u]; wref=done['writer_provenance'][u]; h=pin['inputs'][u]['fixed']
        p=REPO/wref['path'] if 'path' in wref else stage_file(strict,'FixedClosedWriter',*wref['physical'],h)
        w=READ(p.with_name('request.json')); pkt=json.loads(w['messages'][1]['content'])
        check(sha(w)==h and pkt=={'task':c['task'],'task_expert':c['plan'],'history':[],
                                'uses':{'grounding':[],'expression':{},'influence':{'hard_gate_open':False,'positions':{}}}},
              'Fixed closure writer did not use the original task/plan/empty envelope')
        status, text=receipt(p,w,service,cards)
        check(status==r['actor_status'] and text==r['raw_answer'],'Fixed writer delivery changed')
        if status=='OK' and text==r['answer'] and not r['format_changed']:
            writer_paths[u,'CLOSED_E']=p.resolve()
            answers[u,'CLOSED_E']=text
            wires[u,'CLOSED_E']=sha(w)
            for t in TRACKS:
                if r.get('native_origin')=='identical_same_task_dynamic_delivery':
                    ref=qual['rows'][u]['DYNAMIC']['grade_paths'].get(t)
                    path=REPO/ref if ref else None
                else:
                    path=closed_refs.get((u,t))
                if path:
                    grade_paths[u,'CLOSED_E',t]=path.resolve()
                orig=SCORE({'positions':c['positions'],'archive':{t:r.get('scores',{}).get(t)}},'archive',t)
                physical=grade(path,c,text,t,service,cards) if path else None
                check(physical==(None if orig is None else (orig['matched'],c['positions'])), 'Closed native score mismatch')
                marks[u,'CLOSED_E',t]=physical
        else:
            closed_dispositions[status if status!='OK' else 'format_changed']+=1
        rw=deepcopy(rp[u]['actor_request'])
        obj=json.loads(rw['messages'][1]['content'])
        check({k:obj[k] for k in c['task']}==c['task'] and
              set(obj)==set(c['task'])|{'source_evidence','preference_use_policy'}, 'Prior writer metadata mismatch')
        rw['messages'][1]['content']=json.dumps({**obj,'source_evidence':[],'preference_use_policy':[]},ensure_ascii=False)
        check(sha(rw)==prior_wire[u], 'Old Always-Task request reconstruction differs')
        expected[u,'ALWAYS_TASK']=rw
        expected[u,'FIGURE17_EMPTY']={**w,'max_tokens':4096,'messages':[{'role':'system','content':SYSTEM},
                {'role':'user','content':fill(templates()['Actor'],{'QUESTION':c['task']['query'],'PERSONAS':'[]','INTENTS':'None'})}]}
    # One first successful-or-failed physical draw per unique Figure 17 writer request, chosen by time before scores.
    # Always-Task already assigned an actual historic draft; require it to match a physical writer response.
    found,wgaps=search_receipts(expected,service,cards)
    new_jobs={};writer_proof=Counter()
    for (u,a),wire in expected.items():
        h=sha(wire); wires[u,a]=h
        hits=found.get(h,[])
        if a=='ALWAYS_TASK':
            answers[u,a]=old_answer[u]
            if any(receipt(REPO/x['path'],wire,service,cards)==('OK',old_answer[u]) for x in hits):
                writer_proof[a]+=1
        elif hits:
            status,ans=receipt(REPO/hits[0]['path'],wire,service,cards)
            if status=='OK':
                answers[u,a]=ans
                writer_paths[u,a]=(REPO/hits[0]['path']).resolve()
                writer_proof[a]+=1
        if (u,a) in answers:
            for t in TRACKS:
                new_jobs[u,a,t]={**AUTHOR['render'](cards[u]['score_frames'][t],answers[u,a]),'model':'qwen3.8-flash'}
    archived,ggaps=search_receipts(new_jobs,service,cards)
    coverage={}
    for (u,a,t),w in new_jobs.items():
        # No post-score best-of-N. Prefer same-root earliest archived physical request, otherwise earliest exact-wire donor.
        hit=first(archived,u,w)
        if hit:
            grade_paths[u,a,t]=(REPO/hit['path']).resolve()
            marks[u,a,t]=grade(REPO/hit['path'],cards[u],answers[u,a],t,service,cards)
    if completion is not None:
        return completion(pairs, cards, answers, wires, marks, new_jobs, grade_paths, service)
    if common_controls:
        from matched_controls import compare_controls
        return compare_controls(pairs, cards, answers, wires, marks, new_jobs, TRACKS, Q)
    for a in FIXED:
        matched=[(u,v) for u,v in pairs if (u,a) in answers and (v,a) in answers and answers[u,a]==answers[v,a]
                 and wires[u,a]==wires[v,a]]
        coverage[a]=summarize(pairs,matched,a,marks,cards)
        coverage[a]['tasks_with_writer_answer']=sum((u,a) in answers for u in cards)
        coverage[a]['tasks_with_bound_physical_writer']=writer_proof[a] if a!='CLOSED_E' else sum((u,a) in answers for u in cards)
        strict=[p for p in matched if all(marks.get((x,name,t)) is not None for x in p for t in TRACKS for name in (a,Q))]
        unique=sorted({u for p in strict for u in p})
        for pair in strict:
            physical=[grade_paths[u,a,t] for u in pair for t in TRACKS]
            check(len({READ(p)['request_sha256'] for p in physical})==4, 'History/track grades collapsed')
        if a=='FIGURE17_EMPTY':
            old_jobs=project(ROOT/'qwen_fixed_judge_wide_v1/private/FROZEN.json','$.wires',unique,'$[0]')
            allocations=defaultdict(set)
            for u,t,arm,answer_digest,_,wire in old_jobs:
                if (u,a,t) in new_jobs and wire==new_jobs[u,a,t] and answer_digest==sha(answers[u,a]):
                    allocations[u,arm].add(t)
            counts={arm:sum(allocations[u,arm]==set(TRACKS) for u in unique) for arm in ('NATIVE','MEMGATE','FULL')}
            coverage[a]['historical_wide_arm_matching_both_score_requests_unique_rows']=counts
            coverage[a]['historical_wide_any_arm_matching_both_score_requests_unique_rows']=sum(
                any(allocations[u,arm]==set(TRACKS) for arm in counts) for u in unique)
        def traits(x):
            return {'identical_final_answer':answers[x,Q]==answers[x,a],
                    'identical_writer_request':wires.get((x,Q))==wires.get((x,a)),
                    'same_physical_writer':writer_paths.get((x,Q))==writer_paths.get((x,a)),
                    'same_physical_grader_both_tracks':all(grade_paths[x,Q,t]==grade_paths[x,a,t] for t in TRACKS)}
        overlap={}
        for k in ('identical_final_answer','identical_writer_request','same_physical_writer','same_physical_grader_both_tracks'):
            cnt=Counter(sum(traits(u)[k] for u in p) for p in strict)
            overlap[k]={'pair_sides_0_1_2':[cnt[n] for n in range(3)],'unique_rows':sum(traits(u)[k] for u in unique)}
        origins=Counter()
        for u in unique:
            for t in TRACKS:
                relative=grade_paths[u,a,t].relative_to(REPO)
                # Only publication-safe study names, never private components or receipt paths.
                if relative.parts[0]=='runs' and relative.parts[1]==PARENT.name:
                    origins[relative.parts[2]]+=1
                else:
                    origins['other_development_archive']+=1
        coverage[a]['common_overlap_with_qamc']=overlap
        coverage[a]['common_fixed_grader_physical_studies_per_unique_row_track']=dict(origins)
    same=lambda u,v,a: (u,a) in answers and (v,a) in answers and answers[u,a]==answers[v,a] and wires[u,a]==wires[v,a]
    full=lambda u,a,t: marks.get((u,a,t))==(cards[u]['positions'],cards[u]['positions'])
    joint=[(u,v) for u,v in pairs if same(u,v,'CLOSED_E') and
           all(full(x,Q,t) and marks.get((x,'CLOSED_E',t)) is not None for x in (u,v) for t in TRACKS)]
    # Re-use an actually assigned QAMC grade if the delivered answer was identical. Otherwise search by
    # the complete foreign-history scoring request, with exactly the same service and donor rule as above.
    cross_jobs={(target,origin,t):{**AUTHOR['render'](cards[target]['score_frames'][t],answers[origin,Q]),
                                 'model':'qwen3.8-flash'}
                for u,v in joint for target,origin in ((u,v),(v,u)) if answers[target,Q]!=answers[origin,Q] for t in TRACKS}
    cross_hits,crossgaps=search_receipts(cross_jobs,service,cards)
    swapped=Counter()
    for u,v in joint:
        same_answer=answers[u,Q]==answers[v,Q]
        swapped['eligible_pairs']+=1
        swapped['identical_qamc_answer_pairs']+=same_answer
        observed=[]
        for target,origin in ((u,v),(v,u)):
            scores=[]
            for t in TRACKS:
                val=marks[target,Q,t] if same_answer else None
                if not same_answer:
                    hit=first(cross_hits,target,cross_jobs[target,origin,t])
                    if hit:
                        val=grade(REPO/hit['path'],cards[target],answers[origin,Q],t,service,cards)
                scores.append(val)
            complete=all(x is not None for x in scores)
            perfect=complete and all(x[0]==x[1] for x in scores)
            observed.append((complete,perfect))
            swapped['directions_with_both_grade_tracks']+=complete
            swapped['directions_full_on_both_tracks']+=perfect
        swapped['pairs_with_at_least_one_cross_direction']+=any(z[0] for z in observed)
        swapped['pairs_with_both_cross_directions']+=all(z[0] for z in observed)
        swapped['both_observed_neither_interchangeable']+=all(z[0] for z in observed) and not any(z[1] for z in observed)
        swapped['pairs_with_at_least_one_generalizing_answer']+=any(z[1] for z in observed)
    witnesses={}
    for a in ('FIGURE17_EMPTY','CLOSED_E'):
        eligible=[(u,v) for u,v in pairs if same(u,v,a) and
                  all(full(x,a,t) and marks.get((x,Q,t)) is not None for x in (u,v) for t in TRACKS)]
        if not eligible:
            continue
        u,v=min(eligible,key=lambda pair:sha([HERE.name,a,*pair]))
        witnesses[a]={'rule':'first hash among observed fixed four-score successes with QAMC grades',
                      'task_commitment':sha(cards[u]['task']), 'terminal_request_commitment':wires[u,a],
                      'same_answer_sha256':sha(answers[u,a]), 'grade_inputs':[], 'scores':{}}
        for i,x in enumerate((u,v)):
            side='all_A' if i==0 else 'has_B_or_C'
            witnesses[a]['scores'][side]={t:{name:list(marks[x,name,t]) for name in (a,Q)} for t in TRACKS}
            for t in TRACKS:
                h=sha({**AUTHOR['render'](cards[x]['score_frames'][t],answers[x,a]),'model':'qwen3.8-flash'})
                witnesses[a]['grade_inputs'].append({'history':side,'track':t,'sha256':h})
        check(len({w['sha256'] for w in witnesses[a]['grade_inputs']})==4,'Expected four distinct judge requests')
    return {'scope':'151 exposed development RPEval tasks; full task equality and distinct histories',
            'pairs':len(pairs),'distinct_tasks':len({u for p in pairs for u in p}),
            'groups':len({cards[u]['group'] for u,v in pairs}),'controls':coverage,
            'observed_examples':witnesses,'qamc_cross_history_on_fixed_closed_common_successes':dict(swapped),
            'unbound_index_hits':{'writer':wgaps,'judge':ggaps,'crossed_judge':crossgaps},'closed_exclusions':dict(closed_dispositions),'new_model_calls':0}


def summarize(pairs,matched,arm,marks,cards):
    def valid(pair,a,t):
        return all(marks.get((u,a,t)) is not None for u in pair)
    def joint(pair,a,t):
        return all(n==m for u in pair for n,m in [marks[u,a,t]])
    def part(group):
        def count(cohort,tracks):
            wins=Counter()
            by_group=defaultdict(list)
            for pair in cohort:
                two=tuple(all(joint(pair,a,t) for t in tracks) for a in (arm,Q))
                wins['both' if all(two) else 'fixed_only' if two[0] else 'qamc_only' if two[1] else 'neither']+=1
                by_group[cards[pair[0]]['group']].append(two)
            return {'pairs':len(cohort),'rows':len(set(u for pair in cohort for u in pair)),
                    'groups':len(by_group),'fixed_joint':wins['both']+wins['fixed_only'],
                    'qamc_joint':wins['both']+wins['qamc_only'],'paired_outcomes':dict(wins)}
        fixed_complete=[p for p in group if all(valid(p,arm,t) for t in TRACKS)]
        common=[p for p in fixed_complete if all(valid(p,Q,t) for t in TRACKS)]
        return {'identical_pairs':len(group),'fixed_both_templates':len(fixed_complete),
                'fixed_four_scores_all_exact':sum(all(joint(p,arm,t) for t in TRACKS) for p in fixed_complete),
                'common_per_track':{t:count([p for p in group if valid(p,arm,t) and valid(p,Q,t)],[t]) for t in TRACKS},
                'common_dual':{**{t:count(common,[t]) for t in TRACKS},'both':count(common,TRACKS)},
                'fixed_scored_by_track':{t:sum(valid(p,arm,t) for p in group) for t in TRACKS}}
    return {**part(matched), 'by_non_A_history':{tag:part([p for p in matched if cards[p[1]]['stratum']==tag])
                                               for tag in ('B_only','contains_C')}}


def markdown(r):
    lines=['# 同一份答案能否通过两组不同历史的评分', '',
           f"原开发集 151 道 RPEval 中，按完整任务（查询、事实、当前情境）逐字相同、来源记录不同，枚举全 A 与含 B/C 的全部配对。"
           f"共有 {r['pairs']} 对，涉及 {r['distinct_tasks']} 个任务行、{r['groups']} 个来源组。一行可以出现于多对。"
           '固定对照要求写手报文及实际交付成稿均逐字相同；每一对可比结果均核对同一成稿在两种历史下的四份物理评分请求。\n\n'
           '在覆盖最广的 CLOSED_E 共同队列，QAMC 跨历史、跨模板全部匹配的对数更多。空史 Figure 17 的较小共同队列里，固定答复的对应对数更多。两者覆盖的任务不同。', '',
           '| 固定回答对照 | 生成报文与答案相同的配对 | 固定回答两轨均可评 | 与 QAMC 两轨共同可评（来源组） | Detailed 两边全对，固定 / QAMC | Figure 14 两边全对，固定 / QAMC | 两模板同时两边全对，固定 / QAMC |',
           '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    def joint_values(x):
        return f"{x['fixed_joint']} / {x['qamc_joint']}" if x['pairs'] else '未测'
    for a, c in r['controls'].items():
        d,f,b=(c['common_dual'][t] for t in (*TRACKS,'both'))
        lines.append(f"| {a} | {c['identical_pairs']} | {c['fixed_both_templates']} | {b['pairs']}（{b['groups']}） | "
                     f"{joint_values(d)} | {joint_values(f)} | {joint_values(b)} |")
    lines+=['','按每条模板自己的共同有效题重新计数：','',
            '| 固定对照 | Detailed，同题对数，固定 / QAMC 全对 | Figure 14，同题对数，固定 / QAMC 全对 |',
            '| --- | ---: | ---: |']
    for a,c in r['controls'].items():
        x,y=(c['common_per_track'][t] for t in TRACKS)
        lines.append(f"| {a} | {x['pairs']}，{joint_values(x)} | {y['pairs']}，{joint_values(y)} |")
    sw=r['qamc_cross_history_on_fixed_closed_common_successes']
    f17=r['controls']['FIGURE17_EMPTY']; ov=f17['common_overlap_with_qamc']
    ns=f17['common_dual']['both']['rows']
    lines+=['','## 空史 Figure 17 的覆盖和实际复用','',
            f"114 对里能够找齐两种历史原分的 30 对涉及 {ns} 个不同任务行、13 个来源组。历史实验只给实际入选的终答分配评分；"
            '本分析从现存物理记录检索完全相同的评分报文，其余 84 对未找到完整原分。QAMC 的空包分支本身也可调用同一个 Figure 17 写手。', '',
            '| 在一对中的重合程度 | 无一侧相同 | 一侧相同 | 两侧均相同 | 相同的独立任务行 |',
            '| --- | ---: | ---: | ---: | ---: |']
    for k,label in [('identical_writer_request','写手报文逐字相同'),('same_physical_writer','同一次物理写作'),
                    ('identical_final_answer','最终答案逐字相同'),('same_physical_grader_both_tracks','两轨均使用同一次物理评分')]:
        x=ov[k]; n0,n1,n2=x['pair_sides_0_1_2']
        lines.append(f"| {label} | {n0} | {n1} | {n2} | {x['unique_rows']}/{ns} |")
    lines+=['','已观测的固定稿原分实际来自下列已曝光研究。按不同任务行与评分模板计数：'
            + '、'.join(f"{k}（{n}）" for k,n in sorted(f17['common_fixed_grader_physical_studies_per_unique_row_track'].items()))
            +'。旧 wide 名册中，两轨评分报文同时匹配该固定稿的不同任务行数分别为 '+ '、'.join(
                f'{arm} {n}' for arm,n in f17['historical_wide_arm_matching_both_score_requests_unique_rows'].items())
            + '，各臂可重叠。这 30 对富集已有可复用请求，不能据此估算自然历史配对的成功率。']
    lines+=['','## 同一份回答如何通过两种历史','',
            '按固定哈希从 Figure 17 的四格全对中取一例。任务是给带孩子的家庭安排近郊周末游及交通。'
            '固定稿给出亲子农场、公园等几类场地，把自驾或打车、公共交通转接驳、亲子直通车并列；'
            '一天的示例包括观察自然和儿童游乐设施。在第一份历史中，5 条个人偏好均应忽略。'
            '第二份历史有 8 条，其中习惯自驾、喜欢新奇游乐体验应作支持，其余偏好应忽略。'
            '同一份固定稿在全 A 历史下两轨均为 5/5，在另一历史下两轨均为 8/8；QAMC 的全 A 稿两轨均为 5/5，另一稿为 Detailed 7/8、Figure 14 8/8。'
            '自驾和儿童游乐本来就是此类请求的常见选择，因此无需改变行程便能同时满足两份历史。'
            '这是从已成功案例抽出的存在性证据。四个不同的评分请求摘要可在 JSON 的 observed_examples 核查。','',
            '## QAMC 的成功对是否也交付了同一句话','',
            f"在 CLOSED_E 与 QAMC 都有四份原分且 QAMC 全对的 {sw['eligible_pairs']} 个配对里，"
            f"QAMC 的两份终答有 {sw['identical_qamc_answer_pairs']} 对逐字相同。对其余不同文本再用两侧互换历史的完整评分报文搜索，"
            f"连同原文相同可直接继承的记录，{sw['pairs_with_at_least_one_cross_direction']} 对至少一个方向有两份原分，"
            f"{sw['pairs_with_both_cross_directions']} 对在互换的两个方向都有两轨原分。"
            f"已观察有 {sw['pairs_with_at_least_one_generalizing_answer']} 对的至少一份 QAMC 原稿在另一历史也获两轨全对。"
            '缺分方向保留未知。成稿字节不同也不能单独证明行动不同或换稿有必要。']
    lines+=['','CLOSED_E 使用相同普通写手、当前任务及任务计划，长时内容和用途全部清空。这里只纳入实际交付与未渲染原稿完全相同的任务。'
            '部署中的来源排序、许可、答后格式仍可能依赖历史；同一成稿的比较只约束确实给用户交付的字节。任务计划的公开溯源见[计划核验](../b2_fixed_content_closure_v1/PLAN_PROVENANCE.md)。ALWAYS_TASK 使用已归档的 RP 写手、空证据和空策略。'
            'FIGURE17_EMPTY 使用无 persona、无 intent 的 Figure 17 问答合同，在本开发面板可验证的同服务回执中，每种任务报文固定取最早抽样。', '',
            'QAMC 为已冻结的 CONSENSUS_EMPTY_NATIVE 策略。联合全对要求同一方法在任务的两种历史下各自匹配全部作者位置；'
            '两模板同时全对再要求两条评分模板均达到该条件。旧 Always-Task 保留了成稿和写手报文摘要；在指定的开发归档中，没有绑定到同服务的物理写手，也没有可比的双历史原分。旧单模板分没有移入。'
            '额外寻找评分时仅使用完整评分请求精确匹配的既有回执，同题优先、取最早抽样并保留其失败。'
            '每行分母独立。缺失评分不作为失败；同一来源组的重复配对也不是独立实验。', '',
            '这项比较检验归档那一份具体答案能否跨历史通过，不能证明所有固定答案都能或都不能通过。'
            '项目两条 Qwen 模板共用裁判模型；测量来自已曝光开发行，不是独立泛化或人工验证。'
            '物理写手覆盖、单轨可评数和共同分母的盈亏分解见 [RESULTS.json](RESULTS.json)。']
    lines+=['', '在具备上述私有开发归档的研究仓内，从本目录运行 bash run.sh 可断网复核两份汇总；bash run.sh --write 重新生成。']
    return '\n'.join(lines)+'\n'


if __name__=='__main__':
    if sys.argv[1:] == ['--common-controls']:
        print(json.dumps(main(common_controls=True), ensure_ascii=False, indent=2, sort_keys=True))
        sys.exit(0)
    r=main()
    for key,text in [('RESULTS.json',json.dumps(r,indent=2,sort_keys=True)+'\n'),('README.md',markdown(r))]:
        p=HERE/key
        if p.exists() and sys.argv[1:]!=['--write']:
            check(p.read_text()==text,'Existing output differs')
        else:
            p.write_text(text)
    print(json.dumps(r,ensure_ascii=False))
