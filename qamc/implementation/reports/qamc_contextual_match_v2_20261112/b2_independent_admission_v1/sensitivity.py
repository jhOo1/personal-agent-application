"""Fixed-count development diagnostic. Run python3 -B sensitivity.py smoke|preflight|write|check."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __name__ == '__main__' and not os.environ.get('QAMC_ADMISSION_SENSITIVITY_ENV'):
    prior = HERE.parent/'b2_rpe_released_memadapter_v1/trial.sh'
    launcher = prior.read_text().replace('script="$1/released_comparison.py"','script="$QAMC_SENSITIVITY_SCRIPT"')
    os.environ.update(QAMC_ADMISSION_SENSITIVITY_ENV='1',QAMC_SENSITIVITY_SCRIPT=str(Path(__file__).resolve()))
    os.execvp('bash',['bash','-c',launcher,str(prior),*sys.argv[1:]])

import trial as study
from packet_outcomes import native
from receipts import receipt
from regression import guarded_delivery

REG = 'e911d586a4a13bb04aa1d486cee4e73e35c261b611a14462adc88bbf902ead11'
SALT = 'qamc-b2-independent-admission-closure-null-v1'
REPETITIONS = 20000
TRACKS = ('DetailedJudge','Figure14Judge')
ARMS = ('IPE','MLE')
require,read,sha = study.require,study.read,study.sha


def historical_endpoints():
    pin,cards,base,inputs,_,_,_ = study.collect()
    require(sha(pin) == read(study.REG)['freeze'] == REG, 'Admission registration changed')
    rpe = {u:c for u,c in cards.items() if c['domain']=='RPEval'}
    eligible = {u:c for u,c in rpe.items() if pin['cards'][u]['eligible']}
    require(len(rpe)==151 and len(eligible)==89, 'Unexpected exposed assignment')
    writers = {u:(h,p) for u,a,h,p in pin['preflight'][study.WRITER]['plan']}
    archived = {(t,u,h):p for t in TRACKS for u,a,h,p in pin['preflight'][t]['plan']}
    pairs, exclusions = {},Counter()
    for u,c in eligible.items():
        _,wire,pkt,perm = inputs[u]
        closed = study.compiled_closed(wire,pkt)
        h,p = writers[u]
        require(h==sha(closed), 'Unregistered all-closed writer')
        if not p:
            exclusions['closed_writer_not_archived']+=1
            continue
        rr = receipt(p,closed,pin['service'])
        if rr['status']!='OK' or base[u]['actor_status']!='OK':
            exclusions['missing_delivery']+=1
            continue
        text = guarded_delivery(rr['answer'],perm,c['sources'])
        endpoint = dict(uid=u,method='CLOSE',benchmark='RPEval',actor_status='OK',answer=text,scores={})
        for t in TRACKS:
            if text == base[u]['answer']:
                endpoint['scores'][t] = base[u].get('scores',{}).get(t)
                continue
            frame = c['score_frames'][t]
            w = {**study.ext.RPE_HELP['DATA'].judge_wire_for(frame,text),'model':pin['model']}
            path = archived.get((t,u,sha(w)))
            if path:
                reply = receipt(path,w,pin['service'])
                endpoint['scores'][t] = study.ext.RPE_HELP['CROSS']['score'](reply,c['positions'],t)
        grades = [[native(c,side,t) for t in TRACKS] for side in (base[u],endpoint)]
        if any(v is None for side in grades for v in side):
            exclusions['incomplete_joint_grade']+=1
            continue
        pairs[u] = {'group':c['group'],'positions':c['positions'],
                    'matches':[[v['primary'] for v in side] for side in grades],
                    'answers':[sha(base[u]['answer']),sha(text)]}
    require(len(pairs)+sum(exclusions.values())==len(eligible),'Incomplete eligibility accounting')
    return rpe,eligible,pairs,exclusions


def signed(x):
    return 'win' if x>0 else 'loss' if x<0 else 'tie'


def summaries(ds,groups,actions,iterations=REPETITIONS):
    n = len(ds)
    require(n and set(ds)==set(groups) and all(set(arm)==set(ds) for arm in actions.values()),'Empty or inconsistent support')
    ids = sorted(ds)
    pos = {u:i for i,u in enumerate(ids)}
    changes = [ds[u] for u in ids]
    by_group = defaultdict(list)
    for u in ids:
        by_group[groups[u]].append(pos[u])
    closed = {a:{pos[u] for u,v in decisions.items() if v=='CLOSE'} for a,decisions in actions.items()}
    group_k = {a:{g:len(chosen.intersection(iset)) for g,iset in by_group.items()} for a,chosen in closed.items()}
    counters = {(a,j,mode):Counter() for a in actions for j in (0,1) for mode in ('global','within_group')}

    def random_key(i,u):
        literal = json.dumps([SALT,i,u],ensure_ascii=False,separators=(',',':'))
        return sha256(literal.encode()).digest()

    for i in range(iterations):
        order = sorted(range(n),key=lambda x:(random_key(i,ids[x]),ids[x]))
        local_order = defaultdict(list)
        for x in order: local_order[groups[ids[x]]].append(x)
        for a,chosen in closed.items():
            samples = (order[:len(chosen)],
                       [x for g,seq in local_order.items() for x in seq[:group_k[a][g]]])
            for mode,sampled in zip(('global','within_group'),samples):
                for j in (0,1):
                    counters[a,j,mode][sum(changes[x][j] for x in sampled)] += 1

    def quantile(counts,p):
        rank = math.ceil(iterations*p)
        seen = 0
        for x,count in sorted(counts.items()):
            seen += count
            if seen>=rank:return x
        raise ValueError('Incomplete permutation distribution')

    out = {}
    for a,chosen in closed.items():
        out[a] = {'closed':len(chosen),'open':n-len(chosen),'tracks':{}}
        for j,t in enumerate(TRACKS):
            stats = {}
            observed = sum(changes[x][j] for x in chosen)
            all_sum = sum(x[j] for x in changes)
            for g,xs in by_group.items():
                group_total = sum(changes[x][j] for x in xs)
                actual = sum(changes[x][j] for x in xs if x in chosen)
                stats[g] = (len(xs),group_k[a][g],actual,group_total)
            signs = Counter(signed(o) for _,_,o,_ in stats.values())
            track = {'observed_delta_vs_all_open':observed,'all_closed_delta_vs_all_open':all_sum,
                     'observed_group_win_tie_loss':{k:signs[k] for k in ('win','tie','loss')}}
            for mode in ('global','within_group'):
                expected = (Fraction(len(chosen)*all_sum,n) if mode=='global' else
                            sum(Fraction(k*s,l) for l,k,_,s in stats.values()))
                dist = counters[a,j,mode]
                require(sum(dist.values())==iterations,'Missing samples')
                leave_out = []
                for l,k,o,s in stats.values():
                    if n==l:continue
                    expected_remaining = (Fraction((len(chosen)-k)*(all_sum-s),n-l) if mode=='global'
                                          else expected-Fraction(k*s,l))
                    leave_out.append(float(observed-o-expected_remaining))
                track[mode] = {'expected_delta':float(expected),'expected_exact':str(expected),
                               'observed_minus_expected':float(observed-expected),
                               'central_95_empirical':[quantile(dist,0.025),quantile(dist,0.975)],
                               'random_ge_observed_count':sum(v for x,v in dist.items() if x>=observed),
                               'draws':iterations,
                               'leave_one_group_out_excess_range':[min(leave_out),max(leave_out)] if leave_out else None}
            out[a]['tracks'][t] = track
    return out


def analyze():
    cards,eligible,pairs,excluded = historical_endpoints()
    done = read(study.SETTLED)
    require(done['freeze']==REG and read(HERE/'OUTCOMES.json')['freeze']==REG,'No verified terminal result')
    choices = {(u,a):r for u,a,r in done['choices']}
    outputs = {(r['uid'],r['method']):r for r in done['rows']}
    good = {a:{u for u in eligible if choices[u,a]['action'] in ('KEEP','CLOSE')} for a in ARMS}
    common = set(pairs).intersection(*good.values())
    for u in common:
        for a in ARMS:
            idx = int(choices[u,a]['action']=='CLOSE')
            row = outputs[u,a]
            require(row['actor_status']=='OK' and sha(row['answer'])==pairs[u]['answers'][idx] and
                    [native(cards[u],row,t)['primary'] for t in TRACKS]==pairs[u]['matches'][idx],
                    'Terminal policy does not realize the frozen endpoint')
    ds = {u:[b-a for a,b in zip(*pairs[u]['matches'])] for u in common}
    groups = {u:cards[u]['group'] for u in common}
    arms = {a:{u:choices[u,a]['action'] for u in common} for a in ARMS}
    return {'registration':REG,'design_sha256':sha((HERE/'SENSITIVITY_PROTOCOL.md').read_bytes()),
            'salt':SALT,'randomizations':REPETITIONS,'assigned':len(cards),'untriggered':len(cards)-len(eligible),
            'triggered':len(eligible),'joint_historical_endpoints':len(pairs),'historical_exclusions':dict(excluded),
            'valid_decisions_by_arm':{a:len(v) for a,v in good.items()},
            'valid_decisions_with_joint_endpoints_by_arm':{a:len(v & pairs.keys()) for a,v in good.items()},
            'excluded_due_to_either_decision_after_endpoint_filter':len(pairs)-len(common),
            'all_methods_common_tasks':len(common),'all_methods_common_positions':sum(cards[u]['positions'] for u in common),
            'panel_source_groups':len({c['group'] for c in cards.values()}),'common_source_groups':len(set(groups.values())),
            'singleton_common_groups':sum(x==1 for x in Counter(groups.values()).values()),
            'methods':summaries(ds,groups,arms),'new_model_calls':0}


def markdown(out):
    lines=['# 同关闭数下，独立准入选中了哪些有利位置？','',
           f"151 道曝光 RPEval 题中 {out['untriggered']} 道未触发，{out['triggered']} 道触发。两种写手成稿及两轨评分均可追溯的有 {out['joint_historical_endpoints']} 道。IPE、MLE 分别在 {out['valid_decisions_by_arm']['IPE']}、{out['valid_decisions_by_arm']['MLE']} 道触发题给出有效动作。四个历史评分都在且两臂动作都有效的共同分母为 **{out['all_methods_common_tasks']} 题、{out['all_methods_common_positions']} 个记忆位置**。其中覆盖 {out['common_source_groups']}/{out['panel_source_groups']} 个来源组，{out['singleton_common_groups']} 个组只有一题。历史端点筛选后另有 {out['excluded_due_to_either_decision_after_endpoint_filter']} 题因任一臂判断缺失而退出共同分母。",'',
           '分数单位是原生位置 Match。实际差和随机期望都相对于保留所有原稿。超额为实际差减随机精确期望。随机尾比例含平局，表示 20,000 次同额抽样中总差至少等于实测的比例。删除一组的范围每次都重算剩余题的实际差与随机期望。[冻结定义](SENSITIVITY_PROTOCOL.md)','','| 臂 | 关闭数 | 轨道 | 随机方式 | 实际差 | 随机期望 | 中央 95% | 超额 | 随机尾比例 | 删一组超额范围 |','| --- | ---: | --- | --- | ---: | ---: | --- | ---: | ---: | --- |']
    group_lines=[]
    for a,m in out['methods'].items():
        for t,track in m['tracks'].items():
            for code,name in [('global','全体同额'),('within_group','各组同额')]:
                x=track[code];lo,hi=x['central_95_empirical'];l,r=x['leave_one_group_out_excess_range']
                lines.append(f"| {a} | {m['closed']} | {t} | {name} | {track['observed_delta_vs_all_open']:+d} | {x['expected_delta']:+.2f} | [{lo}, {hi}] | {x['observed_minus_expected']:+.2f} | {x['random_ge_observed_count']/x['draws']:.1%} | [{l:+.2f}, {r:+.2f}] |")
            signs=track['observed_group_win_tie_loss']
            group_lines.append(f"| {a} | {t} | {signs['win']} | {signs['tie']} | {signs['loss']} |")
    lines+=['','下表按来源组内的实际关闭相对原稿的 Match 总差计方向。组内所有任务均保持原稿或关闭效果恰好相抵都会计为持平。','','| 臂 | 轨道 | 改善组 | 持平组 | 退步组 |','| --- | --- | ---: | ---: | ---: |',*group_lines,'','此处只比较同一关闭配额下的选题。曝光开发数据、单次成稿、缺失筛选和来源组内可供选择的题数都限制了外推。随机抽样描述的是这批固定成稿的参照分布，不能替代重新抽样成稿或独立确认。[结构化结果](SENSITIVITY_RESULTS.json)']
    return '\n'.join(lines)+'\n'


def main():
    sys.addaudithook(study.offline)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=('smoke','preflight','write','check'))
    args=cli.parse_args()
    if args.action=='smoke':
        ds={'a':[4,2],'b':[-2,-1],'c':[1,1]}
        g={'a':1,'b':1,'c':2}
        s=summaries(ds,g,{'X':{'a':'CLOSE','b':'KEEP','c':'KEEP'}},100)
        x=s['X']['tracks'][TRACKS[0]]
        require(x['observed_delta_vs_all_open']==4 and x['global']['expected_exact']=='1'
                and x['within_group']['expected_exact']=='1' and x['within_group']['leave_one_group_out_excess_range']==[0.,3.],
                'Synthetic fixed-count expectation changed')
        print('Offline synthetic sample passed.')
        return
    if args.action=='preflight':
        cards,eligible,pairs,excluded=historical_endpoints()
        print(json.dumps({'assigned':len(cards),'eligible':len(eligible),'joint_endpoints':len(pairs),'excluded':excluded}))
        return
    out=analyze()
    jpath,mpath=HERE/'SENSITIVITY_RESULTS.json',HERE/'SENSITIVITY_READOUT.md'
    md=markdown(out)
    if args.action=='write':
        study.ext.PROBE.freeze(jpath,out)
        if not mpath.exists():
            with mpath.open('x') as f:f.write(md)
    require(read(jpath)==out and mpath.read_text()==md,'Sensitivity outputs changed')
    print(json.dumps({k:out[k] for k in ('all_methods_common_tasks','common_source_groups','randomizations')}))


if __name__=='__main__':
    main()
