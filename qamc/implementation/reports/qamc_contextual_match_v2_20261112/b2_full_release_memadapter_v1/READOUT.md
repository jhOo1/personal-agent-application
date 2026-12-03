# 已归档的 151 道多偏好任务

已把作者 MemAdapter 接入 600 题的外部对照，并用旧回执实际执行了 151 条历史路径。150 条有最终成稿，1 条在第二阶段返回不符合作者格式的内容，保留缺失。两条评分轨道各有 148 道与冻结 QAMC 可比。这批成绩均为开发记录。余下 449 题中有 1 题可复用相同记忆的首阶段归纳，仍需要按自己的问题执行后续步骤。此次没有新调用。[登记](REGISTRATION.json) · [归档覆盖与缺失界](../b2_full_release_evaluation_v1/MEMADAPTER.md)

| 历史分层 | 共同题数 | 共同偏好位 | Detailed Match，QAMC / MemAdapter | Figure 14 Match，QAMC / MemAdapter |
|---|---:|---:|---:|---:|
| 全 A | 59 | 264 | 238 / 62 | 228 / 73 |
| 含 B 且无 C | 24 | 144 | 123 / 92 | 127 / 99 |
| 含 C | 65 | 396 | 294 / 191 | 289 / 224 |

相对 MemAdapter，Detailed 的 310 位净增中，全 A 贡献 176 位，含 B 且无 C 贡献 31 位，含 C 贡献 103 位。最后一组的单位仍是整道混合任务中的全部偏好位置。要判断哪一项硬条件被落实，需要逐项核对答案。该组漏用严重度为 QAMC 46、MemAdapter 44，可行性偏差为 86、92（均越低越好）。在另一份归档的含 C 同题比较中，可行性偏差为 QAMC 86、RP 重建 50。因此优化合法约束时，RP 的具体成稿仍值得优先检查。两个对手各自使用其真实成对分母；此处没有用它们推出三法整榜排名。[与 RP 的逐项比较和真实遗漏案例](../b2_packet_state_policy_v1/AUTHOR_COMPONENTS.md)

原环境运行 `python -B readout.py --archive` 可从已绑定的成稿及评分重算本表。完整评估结束后，`python -B readout.py` 才能读取 600 条分配，分别输出 QAMC 对 MemAdapter 的同题统计和 QAMC、RP、MemAdapter 的三法共同表。[汇总代码](readout.py) · [外部方法入口和恢复条件](PROTOCOL.md)

**净增能归到哪些记忆？** 在 804 个共有位置中，645 个为 A，159 个为 B 或 C。利用每题的总 Match 和标签数逐题求界，QAMC 比 MemAdapter 至少多匹配 184 个 A（Detailed）或 137 个 A（Figure 14）。B/C 的可行净差分别为 −84 至 +126、−80 至 +111。这个界保留与每题总分相容的所有逐位分配；自动评分没有可靠地给出每个位置的实际预测。含 C 整题分层升分与 C 项本身获得改善，证据强度不同。[聚合证据](PREFERENCE_BOUNDS.json) · [可复核计算](preference_bounds.py)
