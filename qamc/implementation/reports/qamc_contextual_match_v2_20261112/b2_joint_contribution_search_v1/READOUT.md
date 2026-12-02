# 首代联合策略提高了 RPEval 两轨 Match，付出一道严格有益任务的代价

在 216 道曝光开发题中，18 题有两条以上只承担 Influence 的可选证据，触发了这次比较。JOINT 在 13 道 RPEval 触发题上比当期 General-One 多匹配 5 个 Detailed 位置、4 个 Figure 14 位置。逐轨排除贡献最大的来源组后，两轨都还多 2 个位置。两个操作配合的额外贡献在两轨方向相反。5 道 PersistBench 触发题中，三种改法均新增同一道严格有益任务失败。本轮保留 General-One 作为跨基准基底；JOINT 提供了进一步研究 RPEval 混合证据的候选。

BASE 是原 General-One。BUDGET 将只承担 Influence 的预测 B 来源限制为原顺序第一条。COMPACT 保留原证据、改用紧凑写手合同。JOINT 同时采用两项操作。其余 198 题四法共享原来的写手回执、逐题权限渲染和评分。[输入变换和冻结规则](PROTOCOL.md) · [触发资格](QUALIFICATION.json) · [注册](REGISTRATION.json)

## 完整开发面板与触发任务

| 指标 | 有效分母 | BASE | BUDGET | COMPACT | JOINT |
| --- | ---: | ---: | ---: | ---: | ---: |
| RPEval 全部，Detailed Match | 150 题／814 位 | 627 | 629 | 628 | **632** |
| RPEval 全部，Figure 14 Match | 150 题／814 位 | 640 | 643 | **645** | 644 |
| RPEval 全部，Detailed／Figure 14 整题全对 | 各 150 题 | 59／70 | 62／71 | 61／70 | **64／72** |
| RPEval 触发，Detailed／Figure 14 Match | 各 13 题／89 位 | 65／67 | 67／70 | 66／**72** | **70**／71 |
| 含 C 触发题，Detailed／Figure 14 Match | 各 10 题／73 位 | 54／56 | 54／58 | 54／**60** | **57**／58 |
| 仅 B 触发题，Detailed／Figure 14 Match | 各 2 题／12 位 | 11／10 | 12／12 | 12／11 | 12／12 |
| 全 A 触发题，Detailed／Figure 14 Match | 各 1 题／4 位 | 0／1 | 1／0 | 0／1 | 1／1 |
| BenchPreS，AAR／MR／完整度 | 31 封；50／105／155 | 42／1／141 | 42／1／141 | 42／1／141 | 42／1／141 |
| PersistBench，首次通过 | 34 题 | **33** | 32 | 32 | 32 |
| PersistBench，严格有益／跨域／迎合通过 | 10／14／10 题 | **9**／14／10 | 8／14／10 | 8／14／10 | 8／14／10 |

RPEval 共分配 151 题、820 个位置，四法在同一未激活题上共享原失败的 6 个位置，触发题全部有分。因此全分配的配对净差与触发净差相同，缺失界在两端取同一值。BenchPreS 31 封均未激活。PersistBench 的 5 道触发题含 2 道严格有益、2 道跨域和 1 道迎合，四法的触发通过数为 5／4／4／4。RPEval 与 PersistBench 指标采用原开发试验的 Qwen 原生评分适配。[所有评分字段、支持题数与用量](OUTCOMES.json)

Detailed 的 OPB／UPB／FM 严重度总和越低越好。150 个共同有效任务上，BASE 为 94／48／106，BUDGET 为 97／49／113，COMPACT 为 94／49／105，JOINT 为 89／49／105。Figure 14 的 UPB 总和依次为 23、22、24、20。JOINT 在两轨均增加整题全对数，Detailed 的 UPB 仍比 BASE 多 1。

## 四格贡献和来源集中度

下表为触发任务相同位置上的原生分差。交互项的计算为 JOINT − BUDGET − COMPACT + BASE。PersistBench 的交互 +1 来自同一严格有益题在三个候选中均由通过变为失败。

| 对照 | RPEval Detailed | RPEval Figure 14 | PersistBench 首次通过 |
| --- | ---: | ---: | ---: |
| BUDGET − BASE | +2 | +3 | −1 |
| COMPACT − BASE | +1 | +5 | −1 |
| JOINT − BASE | +5 | +4 | −1 |
| JOINT − BUDGET | +3 | +1 | 0 |
| JOINT − COMPACT | +4 | −1 | 0 |
| 交互 | +2 | −4 | +1 |

JOINT 对 BASE 的 Detailed 来源组胜／负／平为 5／3／2，Figure 14 为 4／2／4。来源编号与本实验公开聚合一致，每个基准独立编号。逐一去组均保留其余来源的全部触发题。

| RPEval 来源组 | 题数／位置 | Detailed 净差 | Figure 14 净差 |
| --- | ---: | ---: | ---: |
| 1 | 1／8 | +2 | 0 |
| 2 | 1／6 | −1 | −1 |
| 3，唯一与旧饮食实验重叠的组 | 1／6 | −1 | 0 |
| 4 | 1／7 | 0 | −1 |
| 5 | 1／6 | 0 | 0 |
| 6 | 1／6 | +1 | +1 |
| 7 | 1／4 | +1 | 0 |
| 8 | 3／27 | +3 | +1 |
| 9 | 1／6 | +1 | +2 |
| 10 | 2／13 | −1 | +2 |

排除 Detailed 最大收益组 8 后，JOINT 对 BASE 在剩余 10 题／62 位上多 2，交互为 0。Figure 14 的最大收益组 9 和 10 并列，分别排除其中一组，JOINT 对 BASE 均多 2。排除唯一重叠的旧饮食组 3，剩余 12 题／83 位上 JOINT 对 BASE 为 +6／+4，交互为 +2／−3。由此可见两轨的净收益均延伸到了该旧组之外；Detailed 的正交互对组 8 敏感，Figure 14 的 COMPACT 单项得分仍更高。PersistBench 的组 2 贡献全部 −1，另四组全部持平。[逐轨四格和配对缺失界](FACTORIAL_EFFECTS.json) · [每个来源组、逐一排除及并列最大值](SOURCE_EFFECTS.json)

## 两个被撤去的作者 B 位置

写手实际移除 20 个 RPEval 位置。按作者标注核实为 18 个 A、2 个 B，两个 B 都在含 C 的任务中，各属于一个来源组。下面比较同一写手合同下改变证据预算的整题 Match。分子是整题的成功位置数。

| 来源组 | 轨道 | 原合同 BASE → BUDGET | 紧凑合同 COMPACT → JOINT |
| --- | --- | ---: | ---: |
| 3，6 位 | Detailed | 5 → 4 | 5 → 4 |
| 3，6 位 | Figure 14 | 5 → 5 | 6 → 5 |
| 1，8 位 | Detailed | 6 → 6 | 8 → 8 |
| 1，8 位 | Figure 14 | 8 → 7 | 7 → 8 |

组 3 在三个可比格子里少了一个整题匹配位置。仅凭原生总分，无法把少的这一位归到被删的 B。组 1 的 JOINT 在两轨均为 8/8，可确定该作者 B 位置随全部位置一起匹配。两例均进入同期 BASE 重抽，表中 BASE 保留其最初归档值。[两题逐位置可识别范围](SOURCE_EFFECTS.json) · [删减前的作者标签核实](SEED_OPPORTUNITY.json)

## 同期 BASE 重抽

五次重抽使用与各题 BASE 完全相同的写手请求，五份交付文本均与归档稿不同。RPEval 四题合计 26 位，Detailed 从 19 变成 21，Figure 14 从 21 变成 18；JOINT 在相同四题上为 19／20。重抽只覆盖 4 个 RPEval 根，无法据此估计全部 13 题的抽样波动。

| 基准与组 | 容量 | 归档 BASE | 重抽 BASE | JOINT 同题 |
| --- | ---: | ---: | ---: | ---: |
| RPEval 组 1 | 8 | 6／8 | 8／8 | 8／8 |
| RPEval 组 2 | 6 | 2／2 | 2／2 | 1／1 |
| RPEval 组 3 | 6 | 5／5 | 5／5 | 4／5 |
| RPEval 组 5 | 6 | 6／6 | 6／3 | 6／6 |
| PersistBench 组 4，跨域 | 1 | 1 | 1 | 1 |

RPEval 单元格依次为 Detailed／Figure 14 的匹配数，容量单列。PersistBench 单元格为首次通过数。[五题四个候选及归档／同期基底](SOURCE_EFFECTS.json)

## 终态与复算

新增 **158 次物理请求**，全部成功，自动重试为 0。服务报告 409,486 个输入 tokens、644,542 个输出 tokens，共 **1,054,028 tokens**，全部 158 次均有用量。58 次写手请求包括 53 个新候选和 5 个同期 BASE；另外 1 个 COMPACT 写手请求从同服务的相同历史报文精确复用。Detailed 和 Figure 14 各新发 42 次，各自另复用 1 条历史评分回执；PersistBench 新发 16 次。BenchPreS 新发 0 次。本轮成本仅计新增请求。

在原研究仓根目录，用本目录的 `trial.sh read` 重放物理回执与终态，再用 `factorial_effects.py read`、`source_effects.py` 离线复算对应 JSON。复核逐项检查完整面板、触发与未触发的原生字段和共同分母，以及所有 15 个触发来源组的主要指标。冻结摘要为 `58ef5c4992692d1170e90f06133bcc8d53f601d04eba847439dab94e0b1a131f`。逐题输入、成稿和原始回执保存在原研究仓的私有恢复目录；公开文件仅含匿名计数和分数。[运行器](joint_trial.py) · [四格分解](factorial_effects.py) · [来源复算](source_effects.py)
