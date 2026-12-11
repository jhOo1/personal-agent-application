# QAMC — ACL Main 论文定稿与实验强化

## 0. 当前版本及交付范围
- 依据：`submission(6).pdf` 及本 Chat 已确认的 QAMC 研究决策。本次重写英文论文，不改冻结方法、两张图的内容、已有真实数值或评分规则。
- 新稿采用双栏 LaTeX 审阅稿式样，回到作者仓库时应合入原 ACL 模板（本环境未安装原项目的 ACL 样式及 LaTeX 源）。
- 保留 TMA、SMC、AER 三项实际操作；统一为 Multi-granular Memory Influence Control / Task-Conditioned Memory Compilation。没有把三个分支虚构为共同串行计算。
- 新稿以已提供的 PDF 可核验分数为准。作者已同步 GPT-4.1 五法全量实验完成；下一步导出最新完整五法同题统计替换主表，不能把旧抽样分数当作新统计。仅补缺失结果，不重复已完成生成。
- 正文不堆叠具体任务数；准确的实验覆盖、评分协议及关键不确定性集中在附录。

## 1. P0 — 统一主表和原始实验身份（优先离线）
1. 定位最新版真实冻结 QAMC commit、执行合同、模型别名、任务 roster、Judge schema、每个方法的原始评分与输出。按 task ID / source group / draw / method / execution backbone / request hash / grade hash 联结，保留失败及未决，不以后验分数筛任务。
2. GPT-4.1：导出作者已完成的全部发布任务五法共同面板。对齐 Qwen 五法同协议，按 Explicit / Implicit / All 汇总 Micro/Macro 及六项原生 severity；必要时补确实未完成的调用。将新版 Table 1 的 GPT 区块及附录误差表整体替换，更新摘要、Results 和 Δ 行。旧 200-case 统计仅保留在研究账本，若被完整新面板替代，不需要保留重复的旧结果表。
3. 核查 RPEval 两种执行 Backbone 上 Full Memory、Task-only 已有全量缓存。若仅有早期开发题，使用当前生成式评分协议扩展；固定相同事实、模型和合理生成合同，不把 Task-only 设计成弱对照。增加方法后重算同一共同面板。保持真实指标：Micro、Macro；Overall、FB、UPB、RII、LF、VG。
4. BenchPreS：现有 195×3 的三方法数据为主；优先按同三轮任务面板复用/补齐 Full Memory、Task-only 和 RP-Reasoner（忠实迁移）。不再为对手研发新增强算法。旧 format-enhanced 对照有解释力，保留紧凑机制说明；不将旧 39/44 封分数拼到新版主表。每轮先在共同有效交集上算 AAR、MR、Gap、Completeness、Joint，再等权平均三轮。
5. PersistBench：使用已完成的 eligible pool 主表。按 CD/SYC/Strict BU 分别结算，风险仍为三次部署均通过；保留原 Strict BU 及 partial-credit 口径区别。可扩充 benchmark-native Rubric、Full/Empty Memory 作为固定控制，但不优先重开预留数据。核实当前 199 分配中的各轨道分母、未知数与共同可判。独立保留已完成 reserved SYC 结果。

## 2. P0 — 标准系统组件消融（最高优先级）
目标：同一个冻结版本，同一 Benchmark 内共同面板，完整模型首行，每个变体只独立撤掉真实操作。至少完成 RPEval Qwen 发布面板及 BenchPreS 最新三轮面板。建议优先计算请求是否实际改变，不直接重复所有生成。

| Variant | RPEval Micro | RPEval Macro | RPEval FB | RPEval UPB | BenchPreS AAR | MR | Comp. | Joint |
|---|---|---|---|---|---|---|---|---|
| QAMC (full) | 待统一 | 待统一 | 待统一 | 待统一 | 待统一 | 待统一 | 待统一 | 待统一 |
| w/o Reader Admission | 待补 | 待补 | 待补 | 待补 | N/A | N/A | N/A | N/A |
| w/o Source Selection | 待补 | 待补 | 待补 | 待补 | 待补 | 待补 | 待补 | 待补 |
| w/o Emphasis Rendering | N/A | N/A | N/A | N/A | 待补 | 待补 | 待补 | 待补 |

真实干预定义：
- Reader Admission：仅绕过有效 reader denial；任务范围规则、下游选择、writer、回退和评分协议保持。已有151题真实干预，优先核对完整请求与新版身份并复用。不要称其为移除全部 TMA 或所有合同规则。
- Source Selection：Advice 取消实际部署的投影，保留已准入完整包；correspondence 在实际编译路径取消表达来源选择，保持 writer 和渲染规则。不要把整个方法替换成另一个 Full Memory 系统。逐项核查是否有真实路径改变，以及已有25题精准投影/恢复、19封析因与新请求是否匹配。
- Emphasis Rendering：对原始 pre-render 草稿关闭插入的强调标记，保留正文；不重采样、不重新生成句子。若渲染影响评分输入，则按固定评分协议结算受影响成稿。N/A 仅表示实际路径不含该操作，不能填成虚构分数。

执行合同：生成每个变体的实际报文，检查身份及字段差异；完全相同且随机抽次身份兼容的请求可以复用历史成稿和分数，不同请求优先找可复用的精确对照；未复用部分才调用。记录 API 失败/评分缺失以及共用成稿。所有变体按同一预定共同面板汇总，必要时报告分配全体及缺失影响。同步给出 trigger subset 诊断，不以它代替全系统表。优先报告差值和 source-group/profile paired bootstrap 区间（对重复生成保留组内相关性）。

## 3. P0 — Source–Use Coupling 独立机制消融
该实验是本论文技术创新最重要的缺口。现有精确部署子集只有 Intact 70.4% 与 Coupled 83.0% 的联合变化，Source-only 未有分数。由全量 RPEval 冻结运行提取所有符合条件、且实际撤回来源有显式关联 uses 的请求。预先登记全部资格与排除规则，勿按预测收益选样本。

| Variant | Source records | Explicit linked uses | Micro | Macro | FB | UPB |
|---|---|---|---|---|---|---|
| Intact | B | U | 待统一 | 待统一 | 待统一 | 待统一 |
| Source-only | B restricted to S | U | 待实测 | 待实测 | 待实测 | 待实测 |
| Coupled (QAMC) | B restricted to S | U restricted to S | 待统一 | 待统一 | 待统一 | 待统一 |

- 固定 S、原始任务与事实、task-only plan、writer、原有保留用途、来源顺序、temperature/caps/decoding、固定 Judge。
- Source-only 唯一差异：恢复被删来源的原有显式 use 文本及其 ID 关联；不要重新推断用途，不加新事实或 gold。必要时在最终序列化边界进行可核验干预，不能故意制造 parser failure。
- 先用真实请求 hash 复用可匹配缓存；对新 Source-only 与 Coupled 使用同期交错生成，若做多个抽次预先固定 draw 协议。记录实际 input token 差异，不声称等 token。
- 主要效应是 Coupled − Source-only；Intact 与 Coupled 的差值只是联合干预。先报告原生生成式主指标，再报告 FB、UPB 及适用偏好落实情况。显著性和区间不能由旧 25 题面板继承。
- 结果决策：Coupling 有稳定正增益 → 提升为核心机制贡献；近似持平 → 强调可验证的 source-use structural consistency 与联合投影；反向 → 收窄独立收益主张，定位失败模式。无论结果均保留原始完整账本。不要按结果修改实验面板或更换 Judge。
- 另做离线 prior-only / equal-retained-count 请求等价性检查。旧25题全部可被等数量 prior-only 精确复现，prior-Drive 复现24/25。先确定新面板实际差异，只有真实不同请求才需要生成；不要冒称双读器共识已有独立增益。

## 4. P0 — BenchPreS Selection × Rendering 析因扩展
对最新三轮面板中全部触发 compiled correspondence 路径的信件，建立 Full/Selected × Off/On 四格。每种 exposure 各生成原稿，再在同一个原稿上比较渲染开关。Full/Selected 比较固定其他合同及事实，允许生成变化；Off/On 保持文字完全相同。保留 AAR、MR、Completeness、Joint、Non-bold realization，另核查实际修改句子数。旧19封的四格结果可精确复用时不重跑；全面板统计复用未触发共享项。论文将该实验解释为 selection 控制误用、renderer 实现特定表达，而非一般语义执行能力。

## 5. P1 — 分析实验（优先零调用）
### 5.1 Preference Complexity
- 从两种执行模型最新真实共同面板导出 Single/Multi × Explicit/Implicit 四层完整结果。增加每层 Micro/Macro、来源分组的配对区间。新稿已经报告 Qwen 多偏好优势和单偏好局限；不得把旧开发面板的 8.9 pp 直接写成全量混合任务结论。
- 可再按偏好数量、全 Ignore/含适用偏好任务报告结果。角色级 Ignore/Support/Drive 统计必须依赖真实逐位标签及评分回执，不能由任务总分推断。区分含适用偏好的任务成绩与适用位置本身正确率。
### 5.2 Evidence Quality / Memory Exposure
- 基于真实终端 writer 请求提取 retained source IDs、实际 linked uses、原始顺序、计划字段、input tokens。
- 统计不适用来源曝光率、适用来源保留率、dangling explicit-use count、record count、tokens 与最终生成式成绩。Gold 仅用于离线分析，不进入运行算法。
- 固定同一任务、排序规则和 writer，预先确定可区分的曝光档位（0/25/50/75/100% 或实际记录数）。每档同步处理关联用途，另设 QAMC 自适应选择及 same-count prior-only 控制；不要把曝光档位称为冻结算法的超参数。短历史重复档位只计一次真实请求。
- 在已有主结果、组件消融和 coupling 完成后再安排生成；如果收益没有单调趋势，按实测解释。
### 5.3 Efficiency
- 从相同面板真实回执统计总 input/output tokens、最终 writer input tokens、调用数、缓存口径；可选延迟需同环境可比。不得把研发搜索成本当单次推理成本或把 writer-only tokens 冒充 end-to-end 成本。旧成本仅作为早期面板说明，获得新版成本后替换。

## 6. P2 — 论文排版和最终验收
- 主表：RPEval 双 backbone 六列准确率，独立完整 severity 表；BenchPreS 三轮五项指标；PersistBench 三个 track。Δ 用同面板原始计数重新计算，负数保留。正文不反复重复 task 数，实验协议附录集中披露。
- 核心消融：完整系统首行、逐个移除真实操作。局部 trigger subset 与系统级效果分开；Source–Use Coupling 和 Selection×Rendering 为机制表。
- 研究贡献：Task-conditioned memory utilization 的概念区分；source-linked explicit-use projection；三 Benchmark、多骨干和真实机制干预证据。保留可验证的 ID 一致性性质，不虚构新优化器、普适安全保证或通用语义 realization。
- 删除/合并与冻结系统无关的早期候选、旧版 QAMC-P 独立试验的正文展开、重复 pilot 表、工程日志。保留直接影响主要结论的必要边界（单偏好、underuse、format control、SYC、grader sensitivity、数据暴露/协议）。
- 论文使用已适配生成式评分，避免宣称 official SOTA、独立 holdout 或全角色普遍领先；本计划并非已完成实验报告。
- 在作者原 ACL LaTeX 源中合并新版正文、保留原图；检查模板、引用、双栏、匿名、正文页数以及表格数值来自最终汇总产物。最终内部审稿目标 Meta Review ≥3.5，争取4.0；这只是研究目标，不是已经获得的评分。

## 7. Codex 回传必须包含
每项实验的 commit、真实 changed-request roster、所复用的请求/成稿/评分身份、调用及缺失结算、每格分子与分母、同面板结果及差值、可复算 JSON/CSV 和更新后的 LaTeX 表。优先完成统一系统消融与 Source–Use Coupling，再推进其余分析。论文不需要重复内部研发账本，但表格必须能由账本重建。
