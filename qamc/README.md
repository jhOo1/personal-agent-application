# QAMC 研究档案

**ACL 方法稿（2026-12-20）**　[研究交接与下一阶段计划](implementation/experiments/decision_use_v1/QAMC_HANDOVER_20261220.md) · [论文 PDF](implementation/experiments/decision_use_v1/output/pdf/QAMC_ACL_Working.pdf) · [12 月 18 日交接](implementation/experiments/decision_use_v1/QAMC_HANDOVER_20261218.md)


**新环境从[研究交接](HANDOFF.md)开始，再查[证据索引](EVIDENCE_INDEX.md)。**

当前开发候选在 B2 / General-One 上增加双读器和按证据状态选择写作输入的步骤。新环境可先用一条合成任务核验代码，再查同题开发成绩。[公开运行与验收](implementation/reports/qamc_contextual_match_v2_20261112/b2_packet_state_policy_v1/GENERATOR.md) · [三基准固定对手](implementation/reports/qamc_contextual_match_v2_20261112/b2_packet_state_policy_v1/READOUT.md) · [阶段复查协议](implementation/reports/qamc_contextual_match_v2_20261112/b2_packet_state_policy_v1/PHASE_CHECK_PROTOCOL.md)。

部署时可以[按需生成计划，并在第一张有效保留票后结束复读](implementation/reports/qamc_contextual_match_v2_20261112/b2_demand_driven_readers_v1/README.md)。IPE 优先的端到端入口仅需当前任务、原始候选来源和模型调用回调。334 次已归档部署的逻辑生成请求为原版 1,629 次、仅延迟计划 1,525 次、合并两项优化 1,409 次。331 个共同写手报文逐字相同；一个新走到写手的任务缺少本次序下的独立回执，交付未知。实时延迟与重新采样后的表现仍待验证。

**当前范围与研究优先级见[基准去留决定](BENCHMARK_DECISION_CURRENT.md)。**

QAMC 研究在候选记忆固定的条件下，何时使用历史、历史应影响哪个决定，以及怎样同时减少误用与漏用。当前主要评估 RPEval、BenchPreS 和 PersistBench。开发结果和发布协议可比的确认结果分开记录。

| 研究阶段 | 方法与结论 |
|---|---|
| Preference Is Not Permission | 早期研究检验历史习惯可能被当成新增权限。模拟计划、执行结果、服务缺失分别记录。 |
| QAMC v3、B 系列与 BACE | 比较读侧证据选择、决策绑定、覆盖保护、Strong Gate、单模型与独立 Allow/Deny。已有证据表明更多审查层不会自动带来终答增益。 |
| Style、Incremental、RPEval 与 PrefEval | 用实际应用衡量误用与漏用。RPEval 的小样本中 Incremental 优于原 Style，但来源少，不能推出多条合法偏好同时保留。 |
| 双 View、Matcher、C5 | 逐步隔离表示、选择和生成错误。C5 在 BenchPreS 局部减少误用，RPEval 终答落后 RP 重建版，未选为三基准冠军。 |
| IPE-C、强 Gate、PB_RUBRIC | 当前按基准保留三个强参照。IPE-C 在 RPEval 按任务在历史启用和仅任务端点间选择。Strong Gate 在 BenchPreS 先筛适用历史。PB_RUBRIC 在 PersistBench 用作者规则提示生成。三者不是已验证的统一 SOTA。 |
| AIR、身份绑定、引用指针、局部策略及候选路由 | 探索主体错配、历史曝光与选择。字面引文核验不能证明语义归属，旧稿路由也无法创造此前没有的合法实现。具体实验目录见索引。 |
| CDC、DCR、DREW | 三个完整开发对照。CDC 否决无增量；DCR 局部与共享证据持平，均弱于强稿；DREW 仅在项目生命周期一处获得 PersistBench 净收益，未达到跨来源晋级门槛。 |
| 当前后续方向 | 保留已提名的共同候选。44 道按来源隔离的阶段复查须单独授权；正式封存评价另行授权。 |

- [ACL 排版论文工作稿与构建说明](manuscript/README.md)
- [全部归档目录索引](EXPERIMENT_CATALOG.md)
- [IPE-C 端点对照](reports/IPE-C-READOUT.md)
- [CDC](reports/CDC-RESULTS.md) · [DCR](reports/DCR-RESULTS.md) · [DREW](reports/DREW-RESULTS.md)

历史原始请求、回执、完整题目、模型配置及本机未提交改动保留在原实验工作区。本公开仓库收录核对过的归档材料；来源索引中的路径属于原仓库。

[已核对的历史结果时间线](RESULTS_TIMELINE.md)

[新环境恢复说明](MIGRATION.md)

[代码与提示快照](implementation/README.md)

[强方法与论文对照索引](STRONG_METHODS.md)

[当前研究判断与下一次机制对照](CURRENT_DECISION.md)
