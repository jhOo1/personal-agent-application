"""Render the public table from aggregate statistics only."""
from pathlib import Path
import json
here=Path(__file__).resolve().parent
r=json.loads((here/'RESULTS.json').read_bytes())
o=r['overall']
D,F='DetailedJudge','Figure14Judge'
print('# 写手与证据报文的四格对照\n')
print(f"固定 64 道已曝光任务、26 个来源组。两种模板、四格均有位置评分的任务为 {o['rows']} 道、{o['positions']} 位、{o['groups']} 个来源组。QQ、QS、SQ、SS 的第一个字母指用户报文，第二个指写手系统指令，Q 表示统一系统，S 表示原专项。两个写手使用同一模型和采样设置。\n")
print('| 用户报文 | 写手 | Detailed Match | Figure 14 Match | 双轨整题全对 | 含 C 双轨整题全对 | Detailed OPB / UPB / FM | Figure 14 UPB / LF |')
print('|---|---|---:|---:|---:|---:|---:|---:|')
for a,x in o['arms'].items():
    d=x[D]; f=x[F]; c=r['strata']['contains_C']
    vals=lambda scores,ks:' / '.join(str(scores[k]['sum']) for k in ks)
    names={'Q':'统一','S':'专项'}
    print(f"| {names[a[0]]} | {names[a[1]]} | {d['match']} | {f['match']} | {x['double_exact']}/{o['rows']} | {c['arms'][a]['double_exact']}/{c['rows']} | {vals(d,['OPB','UPB','FM'])} | {vals(f,['UPB','LF'])} |")
print('\n各严重度只比较有对应字段的共同题，越低越好。每项有效数见聚合文件。\n')
print('| 相减的两个组合 | Detailed 净位数；全分配界 | Figure 14 净位数；全分配界 | 逐来源剔除后的净差范围 D / F |')
print('|---|---:|---:|---|')
for name,v in r['contrasts'].items():
    d=v[D]; f=v[F]
    print(f"| {name} | {d['net']:+d}；{d['all_assigned_bounds']} | {f['net']:+d}；{f['all_assigned_bounds']} | {d['omit_one_group']} / {f['omit_one_group']} |")
m=r['reference_comparison']
print(f"\n**同题外部与专项参照。** 再要求归档分数有效后，剩 {m['rows']} 题、{m['positions']} 位。下表全部使用项目 Qwen 双轨评分。\n")
print('| 方法 | Detailed | Figure 14 |\n|---|---:|---:|')
for a,x in m['contracts'].items():
    print(f"| 四格 {a} | {x[D]['match']} | {x[F]['match']} |")
for a,(d,f) in m['archive'].items():
    print(f'| {a} | {d} | {f} |')
print('\n**操作与用量。** 64 道题的两种报文均保留相同的任务和任务计划。31 题改变可见历史，60 题改变用途，其中 Influence 指导变化 35 题、Grounding 40 题、Expression 45 题，可重叠。写手差异是具体的精简交付指令和软篇幅目标，中文约 600 字，完成任务可超长。49 个新增生成均位于 QS 格，其他三格均复用可核验的早期请求。')
for tag,x in r['new_receipts'].items():
    print(f"\n- {tag} 新请求 {x['physical_requests']}；状态 {x['status']}；报告 {x['reported_tokens']:,} token。")
print('\n[冻结协议](PROTOCOL.md) · [登记](REGISTRATION.json) · [完整分层、评分覆盖及缺失界](RESULTS.json) · [真实行为](CASES.md) · [证据解读与决定](DECISION.md)')
