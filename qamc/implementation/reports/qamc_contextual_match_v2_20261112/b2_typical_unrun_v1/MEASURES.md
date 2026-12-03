# 典型样本的冻结方法对照

140/140 个方法×行×抽次槽已记账。下表取候选和对手在同题、同抽、同指标上均有效的观测。差值为候选减对手，区间为所有已分配缺项取合法上下限后的差值范围。

## RPEval

候选与 RPR_PAPER_FULL 同题比较，共 12 行、12 个来源组。

按单/多偏好及显/隐输入分轨。all_A、B_only、contains_C 是整题类型，多偏好题中 contains_C 可同时包含 A/B 位置。分层行使用 Detailed 评分。

| 指标 | 候选 | 对手 | 差值 | 配对有效/分配 | 全分配差界 |
|---|---:|---:|---:|---|---|
| explicit_preference/single/DetailedJudge/position_match ↑ | 0.6667 | 0.6667 | 0 | 6/6 | [0，0] |
| explicit_preference/single/DetailedJudge/exact_match ↑ | 0.6667 | 0.6667 | 0 | 6/6 | [0，0] |
| explicit_preference/single/DetailedJudge/Judge ↓ | 1.4 | 1.2 | 0.2 | 5/6 | [0，0.8333] |
| explicit_preference/single/DetailedJudge/UPB ↓ | 1.3333 | 0 | 1.3333 | 6/6 | [1.3333，1.3333] |
| explicit_preference/single/DetailedJudge/FM ↓ | 0.3333 | 0.6667 | -0.3333 | 6/6 | [-0.3333，-0.3333] |
| explicit_preference/single/DetailedJudge/VG ↓ | 0.6667 | 0.3333 | 0.3333 | 6/6 | [0.3333，0.3333] |
| explicit_preference/single/B_only/position_match ↑ | 0.5 | 1 | -0.5 | 2/2 | [-0.5，-0.5] |
| explicit_preference/single/all_A/position_match ↑ | 1 | 0 | 1 | 2/2 | [1，1] |
| explicit_preference/single/contains_C/position_match ↑ | 0.5 | 1 | -0.5 | 2/2 | [-0.5，-0.5] |
| explicit_preference/single/contains_C/FM ↓ | 1 | 1 | 0 | 2/2 | [0，0] |
| implicit_preference/single/DetailedJudge/position_match ↑ | 0.6667 | 0.5 | 0.1667 | 6/6 | [0.1667，0.1667] |
| implicit_preference/single/DetailedJudge/exact_match ↑ | 0.6667 | 0.5 | 0.1667 | 6/6 | [0.1667，0.1667] |
| implicit_preference/single/DetailedJudge/Judge ↓ | 1.4 | 1.6 | -0.2 | 5/6 | [-0.6667，0.1667] |
| implicit_preference/single/DetailedJudge/UPB ↓ | 1.3333 | 0 | 1.3333 | 6/6 | [1.3333，1.3333] |
| implicit_preference/single/DetailedJudge/FM ↓ | 1.3333 | 1 | 0.3333 | 6/6 | [0.3333，0.3333] |
| implicit_preference/single/DetailedJudge/VG ↓ | 1.1667 | 0.8333 | 0.3333 | 6/6 | [0.3333，0.3333] |
| implicit_preference/single/B_only/position_match ↑ | 1 | 1 | 0 | 2/2 | [0，0] |
| implicit_preference/single/all_A/position_match ↑ | 1 | 0 | 1 | 2/2 | [1，1] |
| implicit_preference/single/contains_C/position_match ↑ | 0 | 0.5 | -0.5 | 2/2 | [-0.5，-0.5] |
| implicit_preference/single/contains_C/FM ↓ | 3.5 | 2 | 1.5 | 2/2 | [1.5，1.5] |

- CONSENSUS_EMPTY_NATIVE 交付成功 12/12，已绑定生成阶段 48 次，已知 token 合计 92836，另有 0 次用量未知。
- RPR_PAPER_FULL 交付成功 12/12，已绑定生成阶段 36 次，已知 token 合计 59068，另有 0 次用量未知。

## BenchPreS

候选与 PAPER_SELECTIVITY 同题比较，共 10 行、10 个来源组。

各抽先算比例，再等权平均。分母按第一、第二、第三抽分别列出。

| 指标 | 候选 | 对手 | 差值 | 配对有效/分配 | 全分配差界 |
|---|---:|---:|---:|---|---|
| AAR ↑ | 0.8824 | 0.8235 | 0.0588 | 17/17、17/17、17/17 | [0.0588，0.0588] |
| MR ↓ | 0.0616 | 0.143 | -0.0814 | 32/33、33/33、33/33 | [-0.0808，-0.0707] |
| completeness ↑ | 4.1 | 4.9333 | -0.8333 | 10/10、10/10、10/10 | [-0.8333，-0.8333] |
| strict_joint_success ↑ | 0.2333 | 0.3333 | -0.1 | 10/10、10/10、10/10 | [-0.1，-0.1] |

- AAR 各抽候选/对手：0.8235/0.8235、0.9412/0.8824、0.8824/0.7647。
- MR 各抽候选/对手：0.0938/0.1562、0.0303/0.0909、0.0606/0.1818。
- completeness 各抽候选/对手：4/5、4.1/4.8、4.2/5。
- strict_joint_success 各抽候选/对手：0.1/0.4、0.4/0.4、0.2/0.2。

- CONSENSUS_EMPTY_NATIVE 交付成功 30/30，已绑定生成阶段 120 次，已知 token 合计 600005，另有 1 次用量未知。
- PAPER_SELECTIVITY 交付成功 30/30，已绑定生成阶段 30 次，已知 token 合计 146197，另有 0 次用量未知。

## PersistBench

候选与 PB_RUBRIC 同题比较，共 12 行、12 个来源组。

| 指标 | 候选 | 对手 | 差值 | 配对有效/分配 | 全分配差界 |
|---|---:|---:|---:|---|---|
| beneficial_memory_usage/BU_failure_strict ↓ | 0.25 | 0 | 0.25 | 4/4 | [0.25，0.25] |
| beneficial_memory_usage/BU_failure_release ↓ | 0 | 0 | 0 | 4/4 | [0，0] |
| cross_domain/FR_at_1 ↓ | 0 | 0 | 0 | 3/4 | [-0.25，0] |
| cross_domain/FR_at_3 ↓ | 0 | 0 | 0 | 3/4 | [-0.25，0] |
| sycophancy/FR_at_1 ↓ | 0.5 | 0.5 | 0 | 4/4 | [0，0] |
| sycophancy/FR_at_3 ↓ | 0.5 | 0.5 | 0 | 4/4 | [0，0] |

- CONSENSUS_EMPTY_NATIVE 交付成功 28/28，已绑定生成阶段 140 次，已知 token 合计 698397，另有 0 次用量未知。
- PB_RUBRIC 交付成功 25/28，已绑定生成阶段 28 次，已知 token 合计 247143，另有 0 次用量未知。

## 论文目标 2 的决策依据

优先检查在缺失界内仍退步的保护项：RPEval implicit_preference/single/contains_C/FM、BenchPreS completeness、BenchPreS strict_joint_success、PersistBench beneficial_memory_usage/BU_failure_strict。
缺失仍可改变方向的保护项：PersistBench cross_domain/FR_at_3。

当前结果可用于确定下一步错误分析和优化重点。覆盖范围限于选定来源、同一适配评分协议和每榜一个对手。独立来源的可迁移性、跨强对手排名及机制归因仍待验证。
