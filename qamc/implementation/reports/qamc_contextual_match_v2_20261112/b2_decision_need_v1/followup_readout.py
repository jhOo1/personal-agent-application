"""Render the secondary development comparison and the no-deletion audit."""
from pathlib import Path
import json

HERE=Path(__file__).resolve().parent
r=json.loads((HERE/'FOLLOWUP_RESULTS.json').read_bytes())
league=r['secondary_league']
audit=league['diet_decomposition']
print('''# 对照复查与候选答案上限

助眠新例驱动的“本人陈述条件后果”分支恢复了该例的无人声建议。相对硬性措辞规则，13 道开发题重新启用有史写手。联合通过从 24 降到 23，含 C 通过仍为 8/84，两轨逐位置从 643/638 变为 640/634（753 位）。只按对话格式恢复有史写手得到 23 对、625/622 位。此次后验开发保留作分析；没有将任一规则写入冻结系统。

## 与已发布方法及内部专项的同题对照
''')
print(f"再要求发布版 MemAdapter 的本地适配与内部饮食专项均有双轨评分，共 {league['pairs']} 对、{league['groups']} 组、{league['rows']} 个不同任务行、{league['positions']} 位。对齐过程验证了原归档行序、任务与来源等价组、位置数，以及冻结 QAMC 与 RP 两轨原分。所有结果均使用项目 Qwen 适配。\n")
print('| 方法 | 联合通过 | Detailed | Figure 14 |\n| --- | ---: | ---: | ---: |')
for a,name in [('CONSENSUS_EMPTY_NATIVE','冻结 QAMC'),('FIGURE17_EMPTY','固定空史'),('PREDICTED_C','仅预测 C'),
               ('SOURCE_COMMITMENT','增加硬性措辞检查'),('REPORTED_EFFECT','再允许用户陈述后果'),
               ('RPR_PAPER_FULL','RP-Reasoner 重建'),('RELEASED_MEMADAPTER','发布版 MemAdapter 适配'),
               ('DIET_COUNT','内部饮食专项 COUNT')]:
    z=league['outcomes'][a]
    print(f"| {name} | {z['joint']} | {z['match']['DetailedJudge']} | {z['match']['Figure14Judge']} |")
print(f"\n在这 {league['pairs']} 对上，读分后逐行挑选空史或 QAMC，双模板联合通过最多 {league['two_endpoint_joint_ceiling']} 对。"
      f"饮食专项通过的配对中，有 {audit['pairs_outside_ceiling']} 对来自两个端点都无法同时满足的配对，"
      f"跨 {league['groups_with_diet_success_outside_ceiling']} 个来源组。"
      f"其中 {audit['entire_pair_outside_deletion_trigger']} 对的两条任务行都未触发饮食删减，分布在 {audit['groups_fully_outside_trigger']} 个组。"
      f"在该专项原脚手架上，把触发时的 COUNT 换成同批普通 BASE 成稿，这些配对仍有 {audit['passes_with_no_deletion_on_same_pairs']} 对通过；"
      f"BASE 在整个共同分母上的通过数范围为 {audit['no_deletion_joint_bounds_on_common_cohort']}。")
w=audit['blocking_row_writer_controls']
print(f"\n上述 {audit['pairs_outside_ceiling']} 对中共有 {audit['distinct_rows_blocking_either_endpoint']} 个不同的瓶颈任务行。"
      f"其中 {audit['blocking_rows_in_nonempty_compact_archive']} 行的原专项确实走非空证据和紧凑写手。"
      f"在这一事后按专项成功选出的子集上，保持该专项的用户报文和生成参数一致，普通重采样 REPEAT 在双轨都全对的行数为 "
      f"{w['REPEAT_both_perfect']}/{w['REPEAT_both_graded']}，限定作用范围的 SCOPE 为 "
      f"{w['SCOPE_both_perfect']}/{w['SCOPE_both_graded']}，COMPACT 为 {w['COMPACT_both_perfect']}/{w['COMPACT_both_graded']}。"
      f"COMPACT 与冻结 QAMC 用户报文相同的有 {w['same_user_message_as_qamc']} 行。这个条件子集不能估计不同写手面向全体任务的成功率。")
print('\n这将下一项干预定位到原专项的准入与成稿合同。没有触发删减的成功应追溯到实际生成路径。该比较尚未把上游准入、写手合同与采样的作用拆开。')
print('\n[全部汇总](FOLLOWUP_RESULTS.json) · [原专项设计](../diet_habit_action_expert_v1/READOUT.md) · [初版规则及结果](READOUT.md)')
