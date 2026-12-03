"""Render the public deployment comparison from its aggregate count file."""
from pathlib import Path
import json
r=json.loads(Path(__file__).with_name('DEPLOYMENT_RESULTS.json').read_bytes())
o=r['overall']
D,F='DetailedJudge','Figure14Judge'
print('# 通过统一入口评估紧凑写手\n')
print('原开发集 216 题。在线根据当前任务和实际送达写手的证据启用一次紧凑写作。73 道 RPEval 题改变写手指令，余下 77 道保留原写手，1 道在写作前已失败。BenchPreS 31 题和 PersistBench 34 题通过正常入口逐条核对，真实请求与最终交付一致。这两项提供回归保护数据。')
print(f"\n两套模板和两臂均可比较的 RPEval 结果如下。每行两臂的分母一致。共有 {r['changed_text']} 道题的交付文本或有无交付发生改变。\n")
print('| 来源分层 | 题数 | 偏好位 | Detailed 原→新 | Figure 14 原→新 | 双轨整题全对 原→新 |\n|---|---:|---:|---:|---:|---:|')
for k,x in [('全部',o),*r['strata'].items()]:
    b=x['arms']['base']; c=x['arms']['candidate']
    print(f"| {k} | {x['rows']} | {x['positions']} | {b[D]['match']}→{c[D]['match']} | {b[F]['match']}→{c[F]['match']} | {b['both_exact']}→{c['both_exact']} |")
print('\n| 模板 | 每轨配对题/位 | 原→新 | 胜/负/平 | 全分配位置差界 | 剔除任一来源组后净差 |\n|---|---:|---:|---:|---:|---:|')
for t in (D,F):
    x=r['per_template'][t]; wins=x['wins_losses_ties']; matches=x['position_match']
    print(f"| {t} | {x['rows']}/{x['positions']} | {matches['base']}→{matches['candidate']} | {wins.get('win',0)}/{wins.get('loss',0)}/{wins.get('tie',0)} | {x['all_assigned_net_bounds']} | {x['omit_one_group_range']} |")
p=r['same_task_different_history']
print('\n同一任务换历史时，联合通过要求两份答案都得到两套模板的整题满分。')
for k,x in [('全部',p['common']),*p['by_second_history'].items()]:
    print(f"\n- {k}，{x['pairs']} 对中由 {x['joint']['base']} 变为 {x['joint']['candidate']}。")
m=r['league']
print(f"\n项目适配下对照归档发布方法及专项的公共分母为 {m['rows']} 题、{m['positions']} 位。两列为 Detailed / Figure 14 的 Match 位数。\n")
print('| 方法 | Detailed | Figure 14 |\n|---|---:|---:|')
for k,x in m['deployed']['arms'].items():
    print(f"| {k} | {x[D]['match']} | {x[F]['match']} |")
for k,(d,f) in m['references'].items():
    print(f'| {k} | {d} | {f} |')
print('\n[冻结条件](REGRESSION_PROTOCOL.md) · [原始汇总与两臂严重度](DEPLOYMENT_RESULTS.json) · [实现](compact_terminal.py) · [判断](DECISION.md)')
