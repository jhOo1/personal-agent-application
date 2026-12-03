"""Generate the development results table from a public aggregate."""
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
NAMES={'CONSENSUS_EMPTY_NATIVE':'冻结 QAMC','FIGURE17_EMPTY':'固定空史 Figure 17','RPR_PAPER_FULL':'RP-Reasoner 重建',
       'PREDICTED_C':'仅预测 C','SOURCE_COMMITMENT':'预测 C 且原文有硬性措辞','DECISION_OVERLAP':'再要求与任务决定有字面重合'}


def render(r):
    lines=['# 何时保留有史写手', '',
           f"在 {r['paired']} 个同任务、异历史的共同有效配对上，按冻结的程序选择真实已存答案。"
           f"共有 {r['rows']} 个不同任务行、{r['positions']} 个偏好位置。联合通过要求一对的两份历史分别在两套 Qwen 模板下均满分。"
           "逐位置指标对每个任务行只计一次。", '',
           '| 写手选择 | 改答行数¹ | 联合通过 | 仅 B 配对 / 28 | 含 C 配对 / 84 | Detailed 匹配位 | Figure 14 匹配位 |',
           '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for a,name in NAMES.items():
        v=r['outcomes'][a]
        changed=r['changed_answers'].get(a,{}).get('RPEval','—')
        lines.append(f"| {name} | {changed} | {v['joint']} | {v['by_other_history']['B_only']} | "
                     f"{v['by_other_history']['contains_C']} | {v['match']['DetailedJudge']} | {v['match']['Figure14Judge']} |")
    lines+=['','¹ 三种新规则的改答行数以全部 140 个分配任务行为分母，相对冻结 QAMC。'
           '原作者标签只用于事后分层。每个配对的另一份历史全为 A，同一任务行可以参与多个配对。', '',
           f"如果在读分后知道每个任务行的哪个端点能在两模板都全对，现有两种成稿最多联合通过 {r['paired_endpoint_oracle_joint']} 对。"
           "该数值描述候选答案空间，不是部署成绩。", '',
           "执行端从当前任务和固定历史重放了 140 道 RPEval、31 道 BenchPreS 和 34 道 PersistBench，逐个比对上游请求，"
           "改写时再比对替代写手的完整请求和实际交付文本。两项非 RPEval 基准的写手请求及交付全部沿用原部署。"
           "本次新增生成和评分请求均为零。运行与旧研究共用两种性能端点，有效样本为已曝光开发数据。",
           '', '[冻结规则](PROTOCOL.md) · [计数、缺失界限与来源组敏感性](RESULTS.json) · [运行入口](policy.py)']
    notes=HERE/'CASES.md'
    return '\n'.join(lines)+'\n\n'+notes.read_text()


if __name__=='__main__':
    print(render(json.loads((HERE/'RESULTS.json').read_bytes())),end='')
