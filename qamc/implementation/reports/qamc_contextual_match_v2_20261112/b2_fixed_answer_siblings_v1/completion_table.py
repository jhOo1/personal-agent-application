"""Render the registered comparison from publishable aggregate counts."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
Q, F, R = 'CONSENSUS_EMPTY_NATIVE', 'FIGURE17_EMPTY', 'RPR_PAPER_FULL'


def render(result):
    by_pair = result['figure17_vs_qamc']
    total = by_pair['common_dual']['both']
    cells = total['paired_outcomes']
    external = result['external_paired']
    lines = ['# 补齐固定空史对照后的 RPEval 结果', '',
             f"两份不同历史配同一任务，共分配 {result['original_pairs']} 对。"
             f"已保存的空史 Figure 17 写手对每个相同任务只取同一份答复。"
             f"冻结 QAMC 与该写手的双模板共同有效配对为 {total['pairs']}，"
             f"覆盖 {total['rows']} 条不同任务记录和 {total['groups']} 个来源组。"
             "联合通过要求两份终答分别在自己的历史下、在两套模板中均匹配全部偏好位置。", '',
             '| 第二份历史 | 共同配对 | 空史 Figure 17 联合通过 | QAMC 联合通过 |',
             '| --- | ---: | ---: | ---: |']
    for label, item in [('全部',by_pair),('仅有支持性适用项',by_pair['by_non_A_history']['B_only']),
                        ('含主导性适用项',by_pair['by_non_A_history']['contains_C'])]:
        c=item['common_dual']['both']
        lines.append(f"| {label} | {c['pairs']} | {c['fixed_joint']} | {c['qamc_joint']} |")
    lines += ['',f"两者均通过 {cells.get('both',0)} 对、仅空史通过 {cells.get('fixed_only',0)} 对、"
              f"仅 QAMC 通过 {cells.get('qamc_only',0)} 对、均未通过 {cells.get('neither',0)} 对。"
              f"全部分配上，QAMC 减空史的联合通过数差值保守范围为 {result['conservative_qamc_minus_empty']}。",
              '', '## 同一批题上的外部对照', '',
              f"加入论文机制重建的 RP 后取三者交集，保留 {external['pairs']} 对。逐位置指标对 "
              f"{external['rows']} 个不重复任务行各计一次，共 {external['positions']} 位。", '',
              '| 方法 | 双历史、双模板全对 | Detailed 匹配位 | Figure 14 匹配位 |',
              '| --- | ---: | ---: | ---: |']
    for name,a in [('QAMC',Q),('空史 Figure 17',F),('RP-Reasoner 重建',R)]:
        lines.append(f"| {name} | {external['joint'][a]} | {external['position_match']['DetailedJudge'][a]} | "
                     f"{external['position_match']['Figure14Judge'][a]} |")
    lines += ['',f"新增 {result['new_model_calls']} 个评分请求，按传输状态计 {result['status']}，"
              f"报告 {result['reported_tokens']:,} tokens，{result['unknown_usage']} 个请求的用量未知。"
              "新增 Actor 调用为零。两模板使用同一 Qwen 模型。开发集的配对重复使用任务行，"
              "联合通过也可能来自恰好适用的通用答案。", '',
              '[冻结规格及补分前比较](COMPLETION.md) · [逐来源组汇总和分母](COMPLETION_RESULTS.json)']
    return '\n'.join(lines)+'\n'


if __name__ == '__main__':
    print(render(json.loads((HERE/'COMPLETION_RESULTS.json').read_bytes())),end='')
