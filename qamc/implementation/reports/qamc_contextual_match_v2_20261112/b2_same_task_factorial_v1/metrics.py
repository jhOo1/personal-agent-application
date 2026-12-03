"""Equal-task factorial contrasts of paired, fully correct deliveries."""
from collections import Counter, defaultdict
from itertools import product
from random import Random
from statistics import mean


def coverage(pairs):
    sides = {r["row"]:r for pair in pairs for r in pair}
    return {"pairs":len(pairs), "assignment_rows":len(sides), "distinct_inputs":len({r["input"] for r in sides.values()}),
            "task_groups":len({r["task"] for r in sides.values()}),
            "source_groups":len({r["source"] for r in sides.values()}),
            "partial_route_inputs":sum(r["partial"] for r in sides.values()),
            "different_final_inputs_by_router_base_enhanced":
                [sum(not r["same_delivery"][i] for r in sides.values()) for i in (0,1)]}


def calc(pairs, tracks, cells, coefs):
    by_task = defaultdict(list)
    sources = {}
    for a,b in pairs:
        assert a["task"]==b["task"] and a["source"]==b["source"] and a["input"]!=b["input"]
        by_task[a["task"]].append((a,b))
        sources[a["task"]] = a["source"]
    result = {"coverage":coverage(pairs),"scores":{}}
    for track, selected in [*[(t,[i]) for i,t in enumerate(tracks)],("both_tracks",[0,1])]:
        by_source = defaultdict(list)
        group_values = []
        counts = Counter()
        for task, group in by_task.items():
            rates = []
            for i,cell in enumerate(cells):
                n=sum(all(r["scores"][i][j]==r["positions"] for r in pair for j in selected) for pair in group)
                counts[cell]+=n
                rates.append(n/len(group))
            group_values.append(rates)
            by_source[sources[task]].append(rates)
        contrasts={}
        for name,coef in coefs.items():
            def effect(x):
                return sum(c*v for c,v in zip(coef,x))
            source_block=[(len(v),sum(map(effect,v))) for v in by_source.values()]
            n=sum(n for n,v in source_block)
            total=sum(v for n,v in source_block)
            omitted=[(total-v)/(n-k)*100 for k,v in source_block if n>k]
            contrasts[name]={"pp":round(total/n*100,4),
                             "leave_one_source_out_pp":[round(min(omitted),4), round(max(omitted),4)] if omitted else None}
            if name in ("router_main","downstream_main","interaction") and len(source_block)>1:
                rng=Random(1203)
                samples=[]
                for _ in range(4000):
                    draw=rng.choices(source_block,k=len(source_block))
                    samples.append(sum(v for k,v in draw)*100/sum(k for k,v in draw))
                samples.sort()
                contrasts[name]["source_cluster_bootstrap_95_pp"]=[round(samples[99],4),round(samples[3899],4)]
        result["scores"][track]={"pair_success":dict(counts),
                "equal_task_percent":{c:round(100*mean(x[i] for x in group_values),4) for i,c in enumerate(cells)},
                "contrasts":contrasts}
    return result


def bounds(pairs,tracks,cells,coefs):
    result={}
    for j,t in enumerate(tracks):
        units=defaultdict(list)
        for pair in pairs:
            limits=[]
            for i in range(len(cells)):
                vals=[None if r["scores"][i][j] is None else r["scores"][i][j]==r["positions"] for r in pair]
                limits.append((all(v is True for v in vals),not any(v is False for v in vals)))
            units[pair[0]["task"]].append(limits)
        out={}
        for name,coef in coefs.items():
            ends=[]
            for high in (False,True):
                vals=[mean(sum(c*ab[int(high==(c>=0))] for c,ab in zip(coef,p)) for p in group)
                      for group in units.values()]
                ends.append(round(100*mean(vals),4))
            out[name]=ends
        result[t]=out
    return result


def analyze(rows, tracks, cells, coefs):
    groups=defaultdict(list)
    for r in rows:
        groups[r["task"]].append(r)
    allocated=[p for g in groups.values() for p in product([r for r in g if not r["applicable"]],
                                                            [r for r in g if r["applicable"]])]
    original=[p for p in allocated if all(r["eligible"] for r in p)]
    assert len(allocated)==114 and len(original)==112
    def complete(r):
        return all(None not in v for v in r["scores"])
    cohort=[p for p in original if all(complete(r) for r in p)]
    missing=Counter()
    for p in original:
        if not all(complete(r) for r in p):
            for row in p:
                for i,c in enumerate(cells):
                    for j,t in enumerate(tracks):
                        if row["scores"][i][j] is None:
                            side = "has_B_or_C" if row["applicable"] else "all_A"
                            missing["/".join((side,c,t))]+=1
    strata={}
    for name,nums in (("shared_both",(0,)),("one_distinct_route",(1,)),("two_distinct_routes",(2,)),
                      ("any_distinct_route",(1,2))):
        group=[p for p in cohort if sum(r["partial"] for r in p) in nums]
        if group:
            strata[name]=calc(group,tracks,cells,coefs)
    assert sum(strata[tag]["coverage"]["pairs"] for tag in ("shared_both","one_distinct_route","two_distinct_routes")
               if tag in strata)==len(cohort)
    return {"new_calls":0,"coverage":{"allocated":coverage(allocated),"original_dual":coverage(original),
            "four_cell_common":coverage(cohort),
            "four_cell_without_original_filter":coverage([p for p in allocated if all(complete(r) for r in p)]),"four_cell_all_valid_single_assignments":sum(map(complete,rows)),
            "missing_pairs_from_original":len(original)-len(cohort), "missing_pair_side_cell_track":dict(missing)},
            "common":calc(cohort,tracks,cells,coefs),"route_strata":strata,
            "equal_task_missing_bounds_pp":{"original_112":bounds(original,tracks,cells,coefs),
                                           "all_allocated_114":bounds(allocated,tracks,cells,coefs)}}


def markdown(r):
    tracks=("DetailedJudge","Figure14Judge")
    track_names=("Detailed","Figure 14")
    cov=r["coverage"]
    combined=r["common"]
    scores=combined["scores"]
    common=cov["four_cell_common"]
    def val(x):
        return f"{x:+.2f}" if x else "0.00"
    lines=["# 同一任务两种历史下，隔离路由和下游增强的贡献","",
        f"在原来的 112 个同任务历史对中，四种方法、两份历史、两套评分均有原分的为 {common['pairs']} 对。"
        f"覆盖 {common['task_groups']} 个完整任务、{common['assignment_rows']} 份任务与历史输入、{common['source_groups']} 个来源组。"
        "两条评分轨道对独立路由收益给出了不同方向的读数。","",
        "| 同一批历史对 | 动态基础 | 静态基础 | 动态增强 | 静态增强 |",
        "|---|---:|---:|---:|---:|"]
    for t,label in zip((*tracks,"both_tracks"),(*track_names,"同时通过两轨")):
        x=scores[t]
        lines.append("| "+label+"，整对成功 | "+" | ".join(str(n) for n in x["pair_success"].values())+" |")
        lines.append("| "+label+"，任务等权 | "+" | ".join(f"{v:.2f}%" for v in x["equal_task_percent"].values())+" |")
    lines+=["","每个完整任务的全 A 历史与有 B/C 的历史两两配对。两侧答案须各自匹配该历史的全部作者位置，才算一对成功。"
            "全 A 侧的期望是忽略，有 B/C 的一侧含支持或主导策略。任务等权先计算同一任务内的成功比例，再对任务取平均。"
            "一个任务可以贡献多对，因此成功对总数与等权差值可能方向不同。","",
            "## 同一分母上的因子效应","",
            "| 任务等权增量（百分点） | Detailed | Figure 14 |","|---|---:|---:|"]
    for name,label in [("router_base","基础下动态减静态"),("router_enhanced","增强下动态减静态"),
                       ("downstream_dynamic","动态路径增强减基础"),("downstream_static","静态路径增强减基础"),
                       ("router_main","路由主效应"),("downstream_main","下游主效应"),("interaction","交互")]:
        lines.append("| "+label+" | "+" | ".join(val(scores[t]["contrasts"][name]["pp"]) for t in tracks)+" |")
    both=scores["both_tracks"]["contrasts"]["router_main"]
    lines+=["","在要求两种历史同时通过两套模板的合取指标上，等权路由主效应为 "+val(both["pp"])
            +" 个百分点，来源组重抽区间为 ["+", ".join(val(x) for x in both["source_cluster_bootstrap_95_pp"])+"]。","",
            "路由主效应平均两种下游设置的动态减静态差。下游主效应平均两种路由设置的增强减基础差。"
            "交互用增强下的路由差减去基础下的路由差。增强同时改变双读器裁决与空包写手选择，这批记录不能继续拆分两者。"
            "动态选择会改变后续提案和内容，静态则恒定启用全部三种能力。","",
            "## 动态路由实际改变了哪些配对","",
            "| 一对内实际选部分能力的侧数 | 对数 | 任务数 | Detailed，四格整对全对 | Figure 14，四格整对全对 |",
            "|---|---:|---:|---|---|"]
    for key,label in (("shared_both","0"),("one_distinct_route","1"),("two_distinct_routes","2"),("any_distinct_route","至少 1")):
        b=r["route_strata"][key]
        vals=[" / ".join(str(n) for n in b["scores"][t]["pair_success"].values()) for t in tracks]
        lines.append(f"| {label} | {b['coverage']['pairs']} | {b['coverage']['task_groups']} | "+" | ".join(vals)+" |")
    distinct=r["route_strata"]["any_distinct_route"]
    different=distinct["coverage"]["different_final_inputs_by_router_base_enhanced"]
    lines+=["","四格顺序仍为动态基础、静态基础、动态增强、静态增强。60 对的两侧在动态条件下也都启用了全部能力，"
            "同一下游设置中的动态和静态交付逐字相同。其余 51 对覆盖 23 个任务、74 份不同输入。"
            f"在这 74 份输入上，基础和增强设置下分别有 {different[0]} 和 {different[1]} 份因切换路由而交付了不同文本。"
            "在这 51 对内对任务等权，增强下动态减静态的 Detailed 和 Figure 14 差值分别为 "
            + "、".join(val(distinct["scores"][t]["contrasts"]["router_enhanced"]["pp"]) for t in tracks)
            +" 个百分点。此处按已观察到的路由事后分层，子集内的任务权重重新计算。主效应和所有分层的完整读数见 [RESULTS.json](RESULTS.json)。","",
            "## 缺失与来源相关性","",
            f"151 个开发分配中，共 {cov['four_cell_all_valid_single_assignments']} 个分配有四格双轨原分。"
            f"原先的 114 个全 A × 含 B/C 组合，在冻结候选与 RP 的双轨共同分母中有 112 对；本次再要求所有四格齐全，少 1 对。"
            "缺少的是含 B/C 历史一侧的静态基础稿，两套模板的原分均不可用。"
            f"直接从全部 114 对取四格共同分母也得到 {cov['four_cell_without_original_filter']['pairs']} 对。"
            "各缺失分的整题是否全对可取两个端点；保留已有分，覆盖全部原 112 对时，等权路由主效应的保守界为 "
            + "、".join("["+", ".join(val(x) for x in r["equal_task_missing_bounds_pp"]["original_112"][t]["router_main"])+"]" for t in tracks)
            +" 个百分点（依次为 Detailed、Figure 14）。这些界只反映缺分。","",
            "| 来源组重抽的描述性 95% 区间（百分点） | Detailed | Figure 14 |","|---|---:|---:|"]
    for name,label in (("router_main","路由主效应"),("downstream_main","下游主效应"),("interaction","交互")):
        lines.append("| "+label+" | "+" | ".join("["+", ".join(val(x) for x in scores[t]["contrasts"][name]["source_cluster_bootstrap_95_pp"])+"]" for t in tracks)+" |")
    lines+=["","以来源组为单位有放回抽样 4,000 次，每次保留组内全部任务和已配对成稿，重新计算任务等权效应。"
            "这是开发样本对来源构成的敏感性分析。原三格已观察，第四格事先登记；本次整对指标和路由分层是事后复算。"
            "同一模型的两套模板共用成稿，重复组对也共享答案。不能据此推断独立样本、独立裁判或上线增益。","",
            "原四格按偏好位置计分时，增强处理在两种路由下两轨净增。改为两种历史各自整题全对后，"
            "Detailed 的下游主效应为正，Figure 14 为负；动态路由的主效应也没有跨轨一致的正向结果。","",
            "## 复核","",
            "恢复原开发归档后，在本目录执行 `python3 -B replay.py`。脚本复用原正式生成与判分的逐报文首抽回放，"
            "验证写手实际交付、绑定同服务且含对应成稿的两份评分，要求复放得到的原四格汇总完全一致。"
            "程序另核对动态路由回执、作者期望分层、完整任务和历史输入的分组、原比较的逐行分数。运行期间禁用网络、子进程及向归档写入。"
            "只有传入 `--write` 才会重新生成本目录的汇总。"
            " [原四格协议](../b2_static_consensus_cross_v1/PROTOCOL.md) · [原四格按位置结果](../b2_static_consensus_cross_v1/READOUT.md) · "
            "[原 112 对终答分析](../b2_same_task_delivery_v1/READOUT.md)"]
    return "\n".join(lines)+"\n"
