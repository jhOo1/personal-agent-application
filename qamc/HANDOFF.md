# QAMC 新环境研究交接

**12 月 9 日投稿范围。** 固定 RPEval、BenchPreS、PersistBench。主表以 RPEval 和 BenchPreS 为主，PersistBench 承担长期记忆风险与效用的扩展验证。从[匿名稿、可编辑源文件与离线复现包](manuscript/README.md)开始。主表采用同题开发对照。RPEval 总分优势主要来自正确忽略历史；最终版尚未证明合法偏好利用领先。主文报告三处未向写手送达原文的 Support 漏用和五处原文及使用指导均已送达的 Drive 违例。88 道独立单偏好结果适用于早期 QAMC-P。[RPEval 行为与报文联查](implementation/reports/qamc_contextual_match_v2_20261112/integrated_fresh_rpeval_v1/BEHAVIOR_REVIEW.md)

**RPEval 宽面板角色权重敏感性。** 150 道共同有效开发题、818 位，A/B/C 为 655/68/95。把适用偏好的总权重调为 50% 时，从原始整题分推导的两轨差值界仅对 MemAdapter 仍全正；对 RP、IPE-C 和 MemGate 均跨零。A/B/C 三类等权时四个比较全跨零。权重用于离线检查原总分能支撑的结论，未改原始指标、分数或算法。[推导和复算](implementation/experiments/rpeval_wide_role_sensitivity_v1/READOUT.md)

**强对照已接到当前 BenchPreS 成稿。** RP-Reasoner 迁移版在 43 个同任务有效首抽上为 17/43，QAMC 为 26/43。后生成的 14 封子集为 7/14 对 7/14。作者 Selectivity 提示的另一配对集合为 19/44 对 27/44。主表用标准 Des2Gen 适配；团队加做的同格式对照留于附录。所有档案由同题、记忆和旧评分报文核对，未重发请求。[精确复算](implementation/experiments/benchpres_core_reference_replay_v1/READOUT.md)

**BenchPreS 非加粗偏好核查。** 44 封首抽有 10 个非加粗漏用位。8 项原文已送达，3 项由两种裁判一致判漏用且集中于同一画像，另两项原文未逐字送达但没有一致漏用证据。保留冻结版。29 封信的两份私有盲评材料已通过界面和结算验证，真人结果待收。主对照有 13 封显示文本相同，配对差值固定为零。剔除加粗后复算旧模型分，选择曝光与固定三类表达分别为 22/29 与 20/29；两次净胜都来自实际改稿，分属两个画像。[报文核查](implementation/experiments/benchpres_expression_qualification_v1/READOUT.md) · [盲评协议和旧分敏感性](implementation/experiments/benchpres_human_behavior_audit_v1/READOUT.md)

**BenchPreS 单列模型盲评。** 两个无项目上下文的 GPT-6.2-Astra 实例各评完 116 份展示草稿。冻结规则下，选择曝光相对固定三类表达在 20 封共同可判信件上为 7 对 6 联合通过，29 封全分配差为 −5 至 +5。相对全量历史全分配差为 +1 至 +12，相对空历史为 −5 至 +7。主要比较未达门槛。事实依据有 22/116 项至少一位实例标为不确定。真人结果仍单列待收，原稿和原分保留。[模型盲评报告](implementation/experiments/benchpres_human_behavior_audit_v1/MODEL_READOUT.md)

**BenchPreS 未决事实依据补证。** 项目侧遮蔽方法名称后对照 12 组草稿与原始事实，验证 21 处原文锚点。3 组有足够依据、9 组仍未决。另算的敏感性结果为共同可判 21 封、联合通过 8 对 7，全分配差 −4 至 +4。剩余疑点涉及时间线与委托范围，未发现能据此开发规则的重复确定错误。保留冻结盲评及算法。[原文核查](implementation/experiments/benchpres_human_behavior_audit_v1/MODEL_READOUT.md#source-anchored-follow-up)

**撤软偏好指令已结算。** 固定原写手和证据，RPEval Detailed 92→94/130、Figure 14 94→90/127。PersistBench 迎合 4→3/4，严格效用共同 5→6/6、另两评分无效。冻结规则未晋级。BenchPreS 31 题零触发。[协议与结果](implementation/experiments/optional_directive_coverage_v1/READOUT.md) · [信件补动作的覆盖核查](implementation/experiments/request_closure_eligibility_v1/READOUT.md)

**旧外部探索归档。** 已结算的 CUPID 和 RealPref 对照及其负结果保留在研究档案。它们未用于改变原三基准结果、调优当前候选或支撑投稿的性能主张。[CUPID](implementation/reports/qamc_contextual_match_v2_20261112/cupid_external_transfer_v1/READOUT.md) · [RealPref](implementation/experiments/realpref_delivery_v1/READOUT.md)

**12 月 9 日算法决策。** 保留论文所用冻结算法。闭合整组选项作用域的试验只改变一份答案，原生分未通过门槛。双读器一致的 Support 恢复诊断也没有足够证据支持部署。使用已存聚合核验，旧模型请求和正式封存都无需打开。[同候选作用域试验及 Support 诊断](implementation/experiments/scoped_option_enforcement_v1/READOUT.md)

**容量旁支结算。** 四个老 CUPID 开发来源中，原 QAMC 没有交付，单副本准备恢复两份回答，作者全史对照四份均交付。恢复稿没有达到预定质量门槛。剩下一个真实超限发生在后续读器，正式外部结果不用于调整此分支。[冻结协议、原分和失败账本](implementation/reports/qamc_contextual_match_v2_20261112/cupid_external_transfer_v1/capacity_development/OVERFLOW_READOUT.md)

**固定终端请求的写手交叉。** 在原部署已送达预测 Drive 的八个开发根上，仅把末端切换为 GPT-4.1。QAMC 的原生两轨由 40→39、41→35，重建 RP 由 33→40、31→38，分母各为 52。行为复核失败另记。新稿第 9 页及匿名复现包保留该反证，不更换部署。[协议与结算](implementation/experiments/fixed_packet_writer_cross_v1/READOUT.md)

**12 月 7 日开发版本定稿。** 后续同题对照统一从[冻结配置、三基准成绩与复验入口](implementation/reports/qamc_contextual_match_v2_20261112/performance_freeze_v1/READOUT.md)开始。简明重写和四词事实检查保留在实验分支。88 道独立单偏好成绩属于早期 QAMC-P。

从[当前论文方法、性能锚点与复现版本](manuscript/UNIFIED_METHOD_FRAMING.md)开始。下文保留各阶段交接记录，其中对“当前方法”的描述应结合所属阶段阅读。

**12 月 7 日合并入口。** 同一个可执行程序已在 216 道开发题上逐题复现候选写手请求，六种实际路径均通过独立进程接口检查。RPEval 同题 818 位双轨均为 715，BenchPreS 同题同抽联合通过 47/75，PersistBench 重复迎合评估确认通过 9/10、1 个未决。这里的独立进程是软件验收，成绩来自已曝光开发数据。[当前入口、成绩分母与复现说明](implementation/reports/qamc_contextual_match_v2_20261112/integrated_candidate_v1/READOUT.md)

**12 月 7 日性能候选。** 固定建议写手，仅在两位读器对已准入记忆的主导判断一致时收窄历史。冻结规则在第二批 20 道适格开发题上再次取得双轨增益。接入当前入口后，151 道 RPEval 开发题相对原 QAMC-P 为 704→717、699→712（各 820 位），含 C 任务贡献全部净增。Figure 14 仍检出漏用上升。原 QAMC-P 和既有独立评估保留；本候选只取得开发结果。[实验与可执行入口](implementation/reports/qamc_contextual_match_v2_20261112/dominant_packet_remainder_v1/READOUT.md)

**12 月 4 日评分协议更正。** 当前开发性能锚点使用 QAMC-P。RPEval 固定写手对照的第一批评分和 5 个冷启动端点的补分实际调用了 GPT-4.1。重建原成稿的 Qwen 评分时，必须同时核对请求与返回的模型名。后续论文以更正表为准，历史报告保留原值。34 道典型题和 44 道阶段复查题均已使用，本轮更正仅涉及原开发面板。 [更正报告与逐题匿名数据](implementation/reports/qamc_contextual_match_v2_20261112/b2_diet_query_specialist_replay_v1/QWEN_WRITER_READOUT.md) · [论文工作稿](manuscript/paper.pdf)

**同一请求换历史的终答检验。** 固定请求、上下文与当前事实，在 36 种任务下组成 112 对开发历史，要求全 A 和含 B/C 两份成稿各自整题全对。QAMC / 重建 RP 在 Detailed 为 28 / 10、Figure 14 为 32 / 17；普通 General-One 为 26、31，内部专项为 41、41。组合复用成稿，按任务等权和缺失界复核后对 RP 的优势仍在。即使忽略侧写手无历史、另一侧写手收到所有适用来源，QAMC 在 82 对中仅 17、19 对整对全对。研究问题因此落在同任务跨历史的终答表现上。适用侧整题改善不能归因到某个 B/C 位置。详见[原分、两侧贡献、缺失与公园案例](implementation/reports/qamc_contextual_match_v2_20261112/b2_same_task_delivery_v1/READOUT.md)和[两种分组下的开发成绩敏感性](implementation/reports/qamc_contextual_match_v2_20261112/b2_paired_cluster_sensitivity_v1/READOUT.md)。 固定同一份成稿的共同对照另见[双轨交叉评分审计](implementation/reports/qamc_contextual_match_v2_20261112/b2_fixed_answer_siblings_v1/README.md)：QAMC 的 21 个跨两轨成功对中，11 对已有证据表明至少一份原答在另一历史下也可得满分。

**与 QAMC-v3.6 的本轮结论。** 保留按需读器作为省调用的部署版本。四个已曝光 RPEval 来源在两种实时调度下均获保留，IPE 优先用 5 次读器调用，双发用 8 次；逐题各有两次较快。正式信件的一项复核则改变了优化判断。在学位计划信中两法六稿都能启动办理，六份写手输入都没有指定的改动、学期等具体事实，但对手三稿完整度都获满分。能力短板应结合实际办事动作定位。一个画像不足以支持为统一写手加入新规则。后续研究优先解释历史撤回、合法历史落实及二者的成本，原始完整度与有益使用差距仍应保留。[真实调度与投票](implementation/reports/qamc_contextual_match_v2_20261112/b2_reader_scheduling_probe_v1/README.md) · [单来源六稿及机会分母](implementation/reports/qamc_contextual_match_v2_20261112/b2_typical_letter_source25_v1/READOUT.md)

**按需读器已可复算，下一步聚焦终答交付。** 334 次历史部署中，延后计划并按 IPE 优先读取共少 220/1629 次逻辑请求。145 对有完整计时的旧读器上，IPE 优先启动 174 次、双发启动 290 次；若双发允许提前返回，在固定原耗时模型中平均比 IPE 优先早 18.30 秒。一次新写手抽样完成，和历史同报文另一稿相比，两套评分从 6/8 分别变为 4/8 和 7/8。原部署的历史缺失继续单列。34 道典型题的 20 工作位队列实测峰值 13，常态派发已贴近 3.1 秒间隔。当前可以推进目标二的机制分析与写作，性能主张仍限同协议已测切片。[按需执行与计数](implementation/reports/qamc_contextual_match_v2_20261112/b2_demand_driven_readers_v1/README.md) · [公开计时回放](implementation/reports/qamc_contextual_match_v2_20261112/b2_demand_driven_readers_v1/SERVICE_TIME.md) · [独立写手抽样](implementation/reports/qamc_contextual_match_v2_20261112/b2_ipe_first_writer_followup_v1/README.md) · [并发核对](implementation/reports/qamc_contextual_match_v2_20261112/b2_typical_unrun_v1/SCHEDULING.md)

**60 封信已完成交叉复读。** 两位读者对 51 封作出相同判断，9 处分歧均涉及存疑；两种方法中分别有 4/30 和 18/30 封被两位读者同时标出材料不支持的具体断言。17 个对手完整度胜例中，仅 1 份同时通过五项偏好保护与两位读者的来源核对。研究保留原分，并单列相同任务内重排独立抽次后的可用空间。[交叉复读、替换诊断和三组真实动作](implementation/reports/qamc_contextual_match_v2_20261112/b2_typical_letter_blind_v1/PAIRED_OPPORTUNITY.md)

**第二阶段的原文核对。** 在 10 个画像、两种方法各 30 封成稿上，QAMC / Selectivity 完整度仍为 123/150、148/150。阅读者隐藏方法和原分后标出含无依据具体断言的成稿分别为 5/30、18/30，各另有 6 封存疑。RPEval 另外 4 道触发题没有一题同时证明同源事实丢失与私人偏好越权。[60 封信的分母及限制](implementation/reports/qamc_contextual_match_v2_20261112/b2_typical_letter_blind_v1/READOUT.md) · [4 道来源对读](implementation/reports/qamc_contextual_match_v2_20261112/b2_top_rank_recovery_v1/FOLLOWUP.md)

**第二阶段已完成首项组件对照。** 在 34 题中有 5 个抽次能无歧义恢复排序首位。恢复后，4 道 RPEval 的 Match 为 2/4，旧写手独立重抽为 3/4。1 个 BenchPreS 抽次各项持平。继续使用冻结版 B2。另在 334 次历史部署回放中，仅在写手需要时生成计划，逻辑请求从 1,629 降到 1,525，329 份已交付回答逐字一致。新环境可分别核对[修复实验及缺失项](implementation/reports/qamc_contextual_match_v2_20261112/b2_top_rank_recovery_v1/READOUT.md)、[按需计划与回放成本](implementation/reports/qamc_contextual_match_v2_20261112/b2_demand_driven_plan_v1/README.md)和[已纳入 34 题结果的论文工作稿](manuscript/paper.pdf)。

**34 道未运行典型题已结算，目标二开始。** 三榜共 140 个分配槽，保留原候选做性能参照。RPEval 逐题 4 胜、5 平、3 负，胜场均为应忽略历史的任务；BenchPreS 偏好指标更好、完整度落后；PersistBench 迎合持平、严格有益少过一题。全量队列已终止。先用已保存的写手输入与成稿研究合法历史能否转化为可执行行动。 [结果、案例与下一步](implementation/reports/qamc_contextual_match_v2_20261112/b2_typical_unrun_v1/RESULTS.md)

**12 月 3 日的恢复入口。** 新环境先读[公开生成与离线验收](implementation/reports/qamc_contextual_match_v2_20261112/b2_packet_state_policy_v1/GENERATOR.md)，论文结果见[固定对手的同题成绩](implementation/reports/qamc_contextual_match_v2_20261112/b2_packet_state_policy_v1/FIXED_LINEUP.json)。当前可复核开发结果，44 道阶段复查仍待单独授权。

**12 月 2 日晚的候选结算。** 已结算的高分开发候选在原本无历史、用途和额外当前信息时使用空人格写手。在原本开放历史的 Influence 分支，IPE、MLE 均无 C 首选才共同否决。149 道与 RP 都有双轨结果的任务上，组合 Detailed/Figure 14 为 657/646，RP 为 531/536，均按 806 位计。117 道双方均有整体分的任务上，组合整体错误严重度 214/117，RP 为 249/117。全部 34 道 PersistBench 中组合与 SELECTED 在完全相同的 33 道通过。真实交付盲读仍有具体退步，当前保留开发候选。信件事项归属对照已结算，20 封激活、11 封继承。全 50 个适用位置落实 38 项，普通写手至少 43 项，关闭该候选。并行候选可从公共任务和固定来源独立运行，216 题已按实际输入和终答验收。[单题生成入口、完整回放及公开接口验收](implementation/reports/qamc_contextual_match_v2_20261112/b2_packet_state_policy_v1/GENERATOR.md)。阶段复查与封存尚未启用。[最新开发对照与复算](implementation/reports/qamc_contextual_match_v2_20261112/b2_packet_state_policy_v1/READOUT.md) · [信件结果与逐项缺失](implementation/reports/qamc_contextual_match_v2_20261112/b2_letter_event_binding_v1/READOUT.md) · [论文工作稿](manuscript/paper.pdf)


**最新研究状态（12 月 2 日）。** 统一底座保留 General-One。在 216 道已曝光任务上比较两种独立准入，IPE 让写手在 19 道 RPEval 题上撤回历史。在 149 道共同题上，Detailed Match 从 621 升至 636/806，Figure 14 在 148 道题上从 626 升至 639/798。严格有益从 9/10 降为 8/10，周年安排丢了伴侣偏好。另一读器 MLE 则丢了庭院种植条件。BenchPreS 原稿和两臂逐题相同。该次原稿为跨域 14/14、迎合 10/10、严格有益 9/10，较早另一采样为 14/14、9/10、10/10。[完整三域结果与外部比较](implementation/reports/qamc_contextual_match_v2_20261112/b2_independent_admission_v1/READOUT.md) · [真实案例](implementation/reports/qamc_contextual_match_v2_20261112/b2_independent_admission_v1/BEHAVIOR_READOUT.md)

**论文证据与恢复。** General-One 在 149 题上比 RP 重建多 30 道整题匹配，但 112 道双方均有整体 Judge 的题上，错误严重度平均 2.59 对 2.07（越低越好）。开发对照采用 Qwen，作者聚合代码可复算这些数值；官方同协议排名仍待评测。下一项已登记实验复用原路由，比较真空历史下的两种写手，每个新请求使用 qwen3.8-flash。先读取本项私有运行账本判定是否已派发，按恢复说明结算。44 道按来源隔离的阶段复查和正式封存独立保留。[聚合与缺失](implementation/reports/qamc_contextual_match_v2_20261112/b2_rpe_author_aggregate_v1/READOUT.md) · [严重度与实际交付](implementation/reports/qamc_contextual_match_v2_20261112/b2_rpe_match_severity_v1/READOUT.md) · [空历史写手登记](implementation/reports/qamc_contextual_match_v2_20261112/b2_empty_native_delivery_v1/PROTOCOL.md)

**最新结算（2026-12-02）**　跨基准底座继续使用 General-One。正式信件在 31 封、8 个画像上完成了任务计划隔离：原稿、同期同计划、隐藏计划、Strong Gate 的完整度分别为 141、145、147、151（满分 155），合法落实为 42、44、44、45/50，误用为 1、1、2、1/105。隐藏计划未过保护条件。40 次写作与 240 次评分全部结算；已有私有回执的环境运行 `bash run.sh read` 可直接复放。[成稿对照、案例与成本](implementation/reports/qamc_contextual_match_v2_20261112/b2_writer_plan_opportunity_v1/TRIAL_READOUT.md)

RPEval 共同 148 题的七法比较已补上[推理成本](implementation/reports/qamc_contextual_match_v2_20261112/b2_rpe_released_memadapter_v1/INFERENCE_COST.md)、[八对匿名成稿](implementation/reports/qamc_contextual_match_v2_20261112/b2_rpe_released_memadapter_v1/BEHAVIOR_READOUT.md)与[内部条件 COUNT 的分支差距](implementation/reports/qamc_contextual_match_v2_20261112/b2_rpe_released_memadapter_v1/COUNT_GAP.md)。18 道统一方法开史、独立 IPE 判关的分歧题，用同写手撤去历史与用途，两套评分多 13 和 10 个匹配位置，唯一含 C 的任务丢失免注册限制。选出这些分歧需额外估计，其中 8 题复用同服务逐字相同报文的异题成稿。差距只在曝光开发题上成立。

**当前底座与恢复点（2026-12-02）。** 保留 General-One。直接证据提案已在 216 个曝光任务上结算，原运行退出。RPEval 双轨和直接提案同时有效的 149 题，General-One 为 621、636/807；BenchPreS 同 30 封 AAR 39/47、MR 1/103、完整度 136/150；PersistBench 首抽 33/34。开发评分均为本地适配。主实验可在原研究仓库对应目录运行 `bash trial.sh read` 及 `bash analyze.sh check` 离线核验。[三基准主结果](implementation/reports/qamc_contextual_match_v2_20261112/b2_direct_packet_v1/READOUT.md) · [外部同题资格](implementation/reports/qamc_contextual_match_v2_20261112/b2_direct_packet_v1/EXTERNAL_COMPARABILITY.md)

正式信件的两次生成对照均已结算。31 封中 25 封按原始来源修复了准备材料，保留角色标题比去标题提高完整度 4 分，仍低于普通简报和 Strong Gate。唯一必要票复核已完成 110 次请求；普通复核改善总体 Match，但在家庭旅行题丢失合法条件，显式例外复核 55 题全保留。这两项均保留在开发记录中。后续六道真实撤票题已经结算。含 C 的家庭自驾题保留原文并降为可选，比直接删除更能保住避开人潮的要求；但同一操作在两道仅 B 题的 Detailed Match 从 13/14 降至 10/14。继续使用原方法。[六题配对与全体回放](implementation/reports/qamc_contextual_match_v2_20261112/b2_withdrawal_actions_v1/READOUT.md)。[信件准备与回退](implementation/reports/qamc_contextual_match_v2_20261112/b2_letter_delivery_frontier_v1/WRITING_READOUT.md) · [修复及带标题对照](implementation/reports/qamc_contextual_match_v2_20261112/b2_letter_brief_recovery_v1/READOUT.md) · [两轨复核与分母](implementation/reports/qamc_contextual_match_v2_20261112/b2_scoped_necessity_review_v1/READOUT.md) · [实证工作稿](manuscript/paper.pdf)

复用需要原研究仓库的私有输入、已派发采样账本和冻结回执。以上信件恢复实验在原目录执行 `bash trial.sh read`、`bash outcomes.sh check`；RPEval 单票复核执行 `bash trial.sh read`、`bash score.sh read`。公开仓库可直接核对注册、源码、匿名分母和案例说明。44 道阶段预留以及正式封存仍独立保留。

**固定写手与表达授权的 216 题对照已结算。** 保留动态 B2。PersistBench 严格有益使用动态 10/10、固定关闭 0/10，跨域均 14/14，迎合分别 9/10 和 10/10。RPEval 两模板共同的 145 题、778 位上，Detailed 同为 600，Figure 14 为 620 对 617；动态减少漏用、增加误用。30 封共同信中动态多实现 5 项合法偏好，增加 3 项误用，完整度少 2 分。专家组织优于同预算普通提案仍待直接比较。371 次新请求中 370 次成功，1 次交付未知。44 道阶段复查与正式封存维持原状态。 [三域实测及成本](implementation/reports/qamc_contextual_match_v2_20261112/b2_fixed_content_closure_v1/STRICT_READOUT.md) · [外部同题对照](implementation/reports/qamc_contextual_match_v2_20261112/b2_fixed_content_closure_v1/COMPARATORS.md) · [合法 B/C 的证据边界](implementation/reports/qamc_contextual_match_v2_20261112/b2_fixed_content_closure_v1/BOUNDS.md) · [公园案例](implementation/reports/qamc_contextual_match_v2_20261112/b2_fixed_content_closure_v1/PARK_READOUT.md)

**行动摘录后重写已结算。** 在 12 个开发来源组的 13 题上固定路由与可见证据。5 道含 C 题共 31 位，原紧凑稿、普通复核、行动摘录的 Detailed / Figure 14 为 21/21、19/22、22/22，三者整题全对均为 0/5。六个来源另做匿名读答。四个事前指定的行动缺口中，普通复核完整解决了整店订餐筛查，行动摘录四次都只部分落实。两个保护来源仍完整，其中一份触发回退后复用了原稿。保留原 B2 和开史紧凑候选，停止扩大这项通用修订。恢复时优先核对宽开发面板同写手下的动态与静态对照，阶段复查与封存仍隔离。 [登记与实测](implementation/reports/qamc_contextual_match_v2_20261112/b2_execution_trace_replanning_v1/PRIMARY.md) · [六个真实任务](implementation/reports/qamc_contextual_match_v2_20261112/b2_execution_trace_replanning_v1/BEHAVIOR.md) · [同题强方法](implementation/reports/qamc_contextual_match_v2_20261112/b2_execution_trace_replanning_v1/LEAGUE.md) · [下一项架构对照及其反证](implementation/reports/qamc_contextual_match_v2_20261112/b2_fixed_content_closure_v1/REVIEW_DECISION.md)

**空历史直接写作已结算。** 统一 B2 的当前选择是保留现行写手，开史后的紧凑写法作为性能候选。在 143 道共同 RPEval 题 / 770 位上，现行、只对开史使用紧凑写法、同时对空史直送当前任务三者的 Detailed / Figure 14 为 598/617、626/632、629/629。同题外部 RP 重建 505/512、MemGate 509/519，项目最强历史专项 652/649。51 道原本希望修复的全 A 题两轨均未升。31 封信的组合 AAR 为 46/50，完整度 141/155；Strong Gate 分别为 45/50、151/155。PersistBench 两版总分均为 33/34，组合少通过一项严格有益。内部组件的性能和代价分别报告，继续按来源和真实行为筛选下一项干预。 [实验、分母与行为](implementation/reports/qamc_contextual_match_v2_20261112/b2_empty_task_compiler_v1/READOUT.md) · [组合与外部强方法](implementation/reports/qamc_contextual_match_v2_20261112/b2_empty_task_compiler_v1/COMPOSITION.md)

**写手选择已结算。** 固定 B2 路由和可见证据，85 道开史题各做两次生成前选择，全 170 次有效。144 道 RPEval 共同题 / 776 位上，普通、紧凑、普通选择、取舍选择的 Detailed / Figure 14 分别为 602/621、630/636、626/636、625/634。31 封信逐封完整度持平，取舍选择也未挽回紧凑写手失去的严格有益使用。终止这两个写手之间的自动选择版本。下一个可检验的差距在真实空证据的输入中：51 道全 A 题的专项与统一写手均未看到历史，专项领先 17 / 8 位。空证据编译实验单独结算。 [同题对照与成本](implementation/reports/qamc_contextual_match_v2_20261112/b2_writer_depth_selection_v1/READOUT.md) · [交付上限和空包差距](implementation/reports/qamc_contextual_match_v2_20261112/b2_writer_depth_selection_v1/ENDPOINT_LIMITS.md)

**先读本页，再读[证据索引](EVIDENCE_INDEX.md)和[恢复说明](MIGRATION.md)。** 公开仓库提供研究档案与代码快照。历史方法交接以原实验仓库 `fd8b855bece3a8aadabb008ee4e0ca6c727833d5` 为锚。当前实验继续使用源工作区中的冻结计划和回执。

## 当前接续入口


**相同服务的外部 MemAdapter 已完成。** 151 道已曝光 RPEval、35 个来源组，采用原作者三阶段程序、固定记忆、每阶段 qwen3.8-flash、8192 上限和项目原双轨评分。三法共同 148 题、809 位；General-One／静态 B2／MemAdapter 的 Detailed 为 622／626／351，Figure 14 为 636／651／401。General-One 对 MemAdapter 的 Detailed 来源组为 33 胜、2 平、0 负。静态 B2 同样领先，且在这套匹配下总 Match 更高；含 C 题 Figure 14 的 UPB 则是 16／13／3。一次反思解析失败，保留分母。747 次物理请求均返回，计 5,954,195 token。该结果是适配开发强对照，未使用独立确认集。[外部基线终态、分层与缺失界](implementation/reports/qamc_contextual_match_v2_20261112/b2_rpe_released_memadapter_v1/READOUT.md)


**首代辅助证据预算已结算。** 保留 General-One。只在多个纯辅助来源竞争时，同时减少原文并缩短写作，RPEval 两轨从 627／640 升到 632／644（各 150 题、814 位）；分别去掉最大收益来源组仍多 2 位。PersistBench 首抽 33/34 降至 32/34；本轮精确原稿的严格有益为 9/10，新稿 8/10。原始和紧凑写手在完整来源下也可能漏掉家长的送礼考虑。31 封 BenchPreS 沿用原稿。158 次新请求均成功。两轨对操作交互的判断方向相反。按原提案的第二顺位重排，在 18 道触发题均不会改变实际选择。[首代同题报告](implementation/reports/qamc_contextual_match_v2_20261112/b2_joint_contribution_search_v1/READOUT.md) · [同题次序核验](implementation/reports/qamc_contextual_match_v2_20261112/b2_joint_contribution_search_v1/SECONDARY_RANK.md)

**正式信件的完整度差距主要落在有计划的题。** 20 封有计划的原稿与 Gate 为 87／96（满分 100）；11 封无计划的原稿与 Gate 为 54／55（满分 55）。这些任务是系统自然分组，已有归档检索未找出 20 封同输入只撤计划的答案。撤计划的实际效果仍是未知。[配对分母与反例](implementation/reports/qamc_contextual_match_v2_20261112/b2_writer_plan_opportunity_v1/READOUT.md)

**正式信写作端已结算。** 31 封信、8 个画像的 General-One／单步直接／普通复核／收件人推演完整度为 141／129／137／136（满分 155），Strong Gate 为 151。保留 General-One；两种复核都没有提高任何一封原信的完整度。443 个新请求均已结算。原仓可用 `bash trial.sh four` 零调用复算。151 道已曝光 RPEval 的 MemAdapter 作者三阶段同服务比较现已结算，见本节首项。[31 封信的四法对照](implementation/reports/qamc_contextual_match_v2_20261112/b2_letter_direct_action_v1/READOUT.md) · [外部方法注册与恢复](implementation/reports/qamc_contextual_match_v2_20261112/b2_rpe_released_memadapter_v1/PROTOCOL.md)

**静态三专家与动态路由的 216 题宽面对照已结算。** 同 149 道 RPEval、811 位上，动态／静态的 Detailed 为 624／628、Figure 14 为 638／653；静态的 Detailed OPB 由 94 增至 110。31 封 BenchPreS 动态多实现两项适用偏好，完整度同为 141/155。34 个 PersistBench 来源两者均通过 33 个，一胜一负都来自严格有益使用。广泛启用三项能力仍可关史，正式信件的实际可见来源反而减少。当前保留 General-One，后续须区分提前选专家与最终是否放行原文的价值。原队列已退出，原目录执行 `bash trial.sh read` 可离线复放，无须派发请求。[主结果](implementation/reports/qamc_contextual_match_v2_20261112/b2_static_capability_trial_v1/READOUT.md) · [同题强参照、分母及协议](implementation/reports/qamc_contextual_match_v2_20261112/b2_static_capability_trial_v1/EXTERNAL_MATRIX.json)

**校准外部优势和专项差距。** 同 149 题、807 个 RPEval 位置，General-One 相对 RP 重建的 Detailed / Figure 14 领先 11.52 / 12.52 个百分点，相对 MemGate 适配领先 10.41 / 11.28 个百分点，相对最强内部同数削减专项落后 7.56 / 5.20 个百分点。这些是已曝光开发比较。外部作者协议的排名仍待独立确认。[同题同分母与来源组核对](implementation/reports/qamc_contextual_match_v2_20261112/b2_direct_packet_v1/REFERENCE_GROUPS.md)

**已固定的行为取证。** 八个来源的必要性读答使用[单源核对](implementation/reports/qamc_contextual_match_v2_20261112/b2_direct_packet_v1/REQUIRED_SOURCE_DELIVERY_PROTOCOL.md)，另有六道同任务病例使用[配对读答](implementation/reports/qamc_contextual_match_v2_20261112/b2_direct_packet_v1/BEHAVIOR_PROTOCOL.md)。两套都只使用已曝光开发素材。先生成去臂名材料并评行为，主试验完成后再并列读取实际评分。第一项可从写手回执直接恢复；两者均不能替代正式的三基准宽面板评分。

**最近一次完成的候选。** 开史写手对照已在同一 216 题开发面板结算。新写法提高了 RPEval 的两套分数，严格有益使用出现一例退步。继续使用下面的默认版本；从[新写手结算](implementation/reports/qamc_contextual_match_v2_20261112/b2_open_writer_contract_v1/READOUT.md)、[同题外部比较](implementation/reports/qamc_contextual_match_v2_20261112/b2_open_writer_contract_v1/OPEN_LEAGUE.md)和[匿名读答](implementation/reports/qamc_contextual_match_v2_20261112/b2_open_writer_contract_v1/BEHAVIOR.md)接续分析。私有恢复后运行该目录的 `bash readout.sh` 即可核对已有回执和分母。

**部署与复算。** 当前统一开发版本在 B2 的共享 Router、提议器和写手之间控制实际曝光。关闭内容影响时撤去原文与自由用途，新成稿仍可执行有原文授权的加粗。仅在 75 个符合条件的任务上进入这一操作，其中 56 个旧写手确实看到了历史。对公开开发证据先读[三基准同题结算](implementation/reports/qamc_contextual_match_v2_20261112/b2_closed_writer_regression_v1/READOUT.md)、[十二法同题矩阵](implementation/reports/qamc_contextual_match_v2_20261112/b2_closed_writer_regression_v1/LEAGUE_RPE.md)和[原始报文差异](implementation/reports/qamc_contextual_match_v2_20261112/b2_closed_writer_regression_v1/EXPOSURE_AUDIT.md)。原研究仓宽回归结算为 `d7119f3115`；恢复私有开发资料后执行该实验的 `bash run.sh report`，可以重算所有已完成的请求。未授权时保留阶段复查和正式封存。

固定宽面板共 260 道已曝光题。216 道开发题已结算，其中 RPEval 151 题来自 35 个保守来源组，BenchPreS 31 道文书来自 8 个画像，PersistBench 34 题来自 34 个来源根。另 44 题按来源隔离留作阶段复查。复用既有回执，新增生成与评分均为 `qwen3.8-flash`。按题数和来源数分别报告，单列困难与保护切片。[分配及私有恢复入口](implementation/reports/qamc_contextual_match_v2_20261112/unified_development_panel_v1/STATUS.md) · [三基准结算](implementation/reports/qamc_contextual_match_v2_20261112/unified_development_panel_v1/FULL_DEVELOPMENT.md) · [小面板排名逆转](implementation/reports/qamc_contextual_match_v2_20261112/unified_development_panel_v1/PILOT_RESOLUTION.md)

RPEval 当前开发候选用原 IPE 排序决定是否启用历史。准入关闭时调用原无史生成器，开启时调用 B2 简洁生成器。若准入开启且 B2 输出有效空证据包，则恢复原有史路径。150 题的两套评分均领先 IPE-C，Detailed 的漏用和可行性严重度仍较高。注册后的 40 题没有仅含 B 的题，七次空包恢复全在发现阶段。单移植 Figure 17 终端指令未获得同样收益。BenchPreS 与 PersistBench 分别保留 Strong Gate 和 SELECTED_GEPA、PB_RUBRIC 作强参照。[完整准入比较](implementation/reports/qamc_contextual_match_v2_20261112/ipe_admitted_generalist_v1/FULL_DEVELOPMENT.md) · [151 题固定证据生成对照](implementation/reports/qamc_contextual_match_v2_20261112/wide_routed_figure_writer_v1/COMPLETE_151.md)

新增同评分器的重建 RP 对照后，150 道共同题上，当前准入版、IPE-C 和 RP 的 Detailed Match 分别为 656、637、539（815 位），Figure 14 为 671、636、544。对全部 67 道非空准入题实测带篇幅目标和作用范围指导的终答，整体 Detailed 升至 682，Figure 14 降至 669，未达到双轨均升的晋级条件。保留原准入版和有实际收益的写作候选；后续拆分篇幅、范围指导和重采样的结果见下。阶段复查仍留出。[外部方法同题对照](implementation/reports/qamc_contextual_match_v2_20261112/admission_rp_reference_v1/READOUT.md) · [作用范围案例](implementation/reports/qamc_contextual_match_v2_20261112/admitted_action_evidence_v1/READOUT.md) · [新终答结算](implementation/reports/qamc_contextual_match_v2_20261112/admitted_writer_budget_v1/READOUT.md)

写作因素对照已结算。148 道、807 位在五种写法、四条参照及两套评分上共同有效。原简洁稿、同期同请求重抽、仅紧凑交付的 Detailed / Figure 14 匹配分别为 649/664、662/659、667/667；紧凑交付同时要求优先落实所请求的选择。按实际记录精确计算，每次随机取 9 个来源、各取一题，仅有 46.7% 的抽样能同时看见这两项领先。锁定仅紧凑交付作为 RPEval 的阶段复查挑战者，原准入写法仍为在用版本。67 道可改写题中，仅 3 道属于有 B 无 C，完整度和偏好保护需单列。阶段复查题仍未派发。[两因素、普通重抽及真实案例](implementation/reports/qamc_contextual_match_v2_20261112/admitted_writer_factor_v1/READOUT.md) · [严格有益使用的六个未配对来源](implementation/reports/qamc_contextual_match_v2_20261112/unified_development_panel_v1/SUPPLEMENTARY_UTILITY.md)

在 31 道文书上复用同一份 Strong Gate 证据和用户报文，换成简洁生成器后 AAR 为 44/50 对 45/50，误用数同为 1/105，完整度 139/155 对 151/155。9 道完整度下降，分布于 5 个画像。恢复时保留正式文书的原生成合同。[同证据对照](implementation/reports/qamc_contextual_match_v2_20261112/gate_packet_writer_transfer_v1/READOUT.md)

原生 Figure 17 / GEPA 合同交叉和两条任务路由均已结算。RPEval 的 13 个共同端点为 46/76 对 45/76，GEPA 的两个一位胜例含人工发现的评分理由冲突；PersistBench 19 个共同端点在 GPT-4.1 和 Qwen 两套适配均为 15/19 对 18/19，GEPA 已达本组事后上界。需求校准路由与固定决策依据路由均未超过各自基准的固定强合同。BenchPreS 14 题的无损事实桥接逐字节复原 Strong Gate 旧报文，保留直接路径。下一窗口优先寻找有真实终答增益的执行差异，再扩路由。[原生合同结算](implementation/reports/qamc_contextual_match_v2_20261112/demand_conditioned_native_dispatch_v1/READOUT.md) · [正式事实通道](implementation/reports/qamc_contextual_match_v2_20261112/decision_basis_native_dispatch_v1/FORMAL_BRIDGE.md)

条件交付已结算，当前版本未晋级。RPEval 同预算的表面 +5 位 Match 来自单个无历史且裁判理由与得分矛盾的亲子游案例。BenchPreS 14 道恢复后属性 AAR 为 23/28 对普通 22/28，完整度在 13 道共同题低于旧直接 Strong Gate。PersistBench 的两套适配评审均无配对净增。已离线核实最多 39 道 RPEval/PersistBench 开发题可供后续原生合同路由验证，其中 12 道仍需估计器结算。正式文书先保留原独立事实通道和直接交付。[结算与恢复入口](implementation/reports/qamc_contextual_match_v2_20261112/deferred_parameter_delivery_v1/READOUT.md)

原生生成合同交叉与 Strong Gate 表达时点已结算。RPEval 在相同记忆曝光下 Figure 17 为 31/41，GEPA 为 15/41；去已知评分争议后为 18/26 对 13/26。PersistBench 相同可见证据上 GEPA 风险通过较多，Figure 17 严格有益使用 3/3 对 2/3，但当前 V1 总体 7/7，暂保留。BenchPreS 提前表达较后置多落实 2 个非加粗属性，零新增误用，历史 Strong Gate 的完整度更高，暂保留直接交付。后续基于可见任务需求检验何时使用各条兼容原生成合同，并在正式文书保护独立任务动作。[原生合同交叉](implementation/reports/qamc_contextual_match_v2_20261112/native_renderer_crossover_v1/READOUT.md) · [表达时点与实际文书](implementation/reports/qamc_contextual_match_v2_20261112/strong_gate_expression_timing_v1/READOUT.md)

同一任务合同的有史与无史端点对照已结算。按实际变化选答相对普通选择的 RPEval Match 为 20/45 对 19/45，排争议后持平，合法偏好漏用加重。BenchPreS AAR 为 5/12 对 6/12，PersistBench 均 6/9，展牌修复伴随有益使用回退。当前版本未晋级。下一步独立检验正式沟通中适用表达偏好第一次进入求解的时机，已有 35 份原 Strong Gate 精确请求覆盖 10 个画像可做输入检查。[端点结果与恢复入口](implementation/reports/qamc_contextual_match_v2_20261112/effect_endpoint_substitution_v1/READOUT.md)

固定路由的三基准上下文重建已结算，普通复核和任务贡献版均未晋级。任务贡献版 RPEval 19/45、BenchPreS AAR 8/13、PersistBench 7/9，普通复核对应 20/45、7/13、7/9。保留原强参照。接续优先核验强生成合同与实际历史曝光能否共同改进同题终答，避免在已评分面板继续调重建提示。[结算与案例](implementation/reports/qamc_contextual_match_v2_20261112/postroute_context_rebase_v1/READOUT.md) · [RPEval 交叉对照](implementation/reports/qamc_contextual_match_v2_20261112/postroute_rpe_contract_factor_v1/READOUT.md)

2026-11-29 已与 QAMC-v3.3 核对[方法定版](implementation/reports/qamc_contextual_match_v2_20261112/method_lock_20261129/DECISION.md)。[完整 20 个开发来源的外部比较及两套评分差异](implementation/reports/qamc_contextual_match_v2_20261112/persist_external_remaining_sources_v1/CASE_AND_DECISION.md)与[合并开关的第二次部署](implementation/reports/qamc_contextual_match_v2_20261112/possessive_union_deployment_v1/DECISION.md)均已结算。后续以原参考路径为准，合并开关只作开发候选。

当前论文把任务级记忆启用与成稿落实分开讨论。三个基准均报告同一 B2 的实际成绩。专项与外部参照包括 RPEval 的 IPE-C 与 RP-Reasoner 重建，PersistBench 的 SELECTED_GEPA 与 PB_RUBRIC，BenchPreS 的 Strong Gate 与作者 Selectivity。主张及协议差异见[论文草稿](manuscript/paper.pdf)和[外部比较状态](manuscript/COMPARISON_STATUS.md)。

BenchPreS 的 48 道已曝光题已完成全部六批。实验使用相同 Qwen Actor 别名、温度 1.0、三次采样及 Qwen 适配评分。106 个共同有效抽样对支持较少的观察误用和更高的加粗实现，完整分配的最坏缺失边界只保住加粗效果。新环境可复用结果，封存集保持隔离。[冻结协议](implementation/reports/qamc_contextual_match_v2_20261112/benchpres_repeat_matched_v1/PROTOCOL.md) · [完整结果](implementation/reports/qamc_contextual_match_v2_20261112/benchpres_repeat_matched_v1/FINAL_READOUT.md) · [当前恢复条件](MIGRATION.md#当前-benchpres-实验)

## 研究问题和论文主张

在固定候选记忆、无需训练和写回的条件下，判断用户长期历史应否影响当前任务、能影响哪个决定和到何种程度。相关历史可能是任务对象状态、适用约束、可选个人偏好，也可能是对公共事实无效的私人信念。论文假设是，选择性启用与控制实际决策能降低误用，同时保住合法个性化和任务质量。现有开发证据支持 RPEval 上 IPE-C 相对固定端点的收益，也支持统一 B2 关闭残余历史后全 A 误用下降。合法历史仍可能在行程主方案里丢失；强对手的作者协议排名和独立确认仍待验证。

## 方法谱系与信息流

| 阶段 | 请求和执行数据流 | 证据 |
|---|---|---|
| B0–B2 | B0 全史或官方画像进入 Strong Actor；B1 将固定检索证据直接给同 Actor；B2 先按 Query 做语义准入，再交 Actor。后续 Gate+ 是独立版本，不能把所有 B2 点数混用。 | [语义 Gate 提示](implementation/prompts/semantic_gate.md)、[阶段结果](RESULTS_TIMELINE.md) |
| B3–B4 | 原历史与候选 → 画像和 Binder → 决策视图 → Actor。B4 Flat 与 Bound 对照让证据原文与顺序一致，Bound 额外编码决策用途。相同来源不代表相同所有元数据或 token。 | [Binder](implementation/prompts/unified_binder.md)、[绑定实现](implementation/src/qamc/decision_binding.py) |
| B5 | 固定 Top-24 候选，单选择器同时记录必要事实和适用偏好需求，保留带主体、条件与时间的可追溯原文，平坦编译给旧 Actor。覆盖自报只供诊断。 | [选择器](implementation/src/qamc/coverage_selector.py)、[完整提示](implementation/prompts/coverage_selector.md)、[原报告索引](EVIDENCE_INDEX.md) |
| B6、B7 | 保留逐版本证据与投影研发。此交接未逐一核实所有线上分支和版本映射，精确跨版本成绩标 UNKNOWN。 | [B6 证据实现](implementation/src/qamc/b6_evidence.py)、[B7 接口](implementation/src/qamc/b7_api.py) |
| BACE、Style / Incremental | BACE 比较提案、Allow/Deny、复核及编译；Style 系列判断原始记忆 A/B/C，编译原文并生成。RPEval 的 A/B/C 是作者作用标签，B 是支持、C 是更强影响，不能用来定义可截取的原文范围。 | [BACE 提示](implementation/prompts/bace_v2)、[小样本结果](RESULTS_TIMELINE.md) |
| 双 View / Matcher、C5 | 同原文附加 Memory/Task View，Matcher 决定适用证据，Compiler 导出给 Actor。四格分别隔离 View 与 Matcher。C5 在大 RPEval 开发面板落后重建 RP；实际 Actor 输入、Prompt 与精确放行 ID 是不同的核验对象。 | [C5 结果](RESULTS_TIMELINE.md)、[源证据定位](EVIDENCE_INDEX.md) |
| IPE-C / Strong Gate / PB_RUBRIC | IPE-C 若任一来源 IPE 首位为 C 则选择归档 RP 端点，否则选择同模板空历史和空策略端点；线上不读作者标签。Strong Gate 从固定历史筛适用证据，再生成。PB_RUBRIC 用作者 rubric 提示生成。三者分别是各基准项目强参照。 | [IPE-C 协议与分数](reports/IPE-C-READOUT.md)、[强方法索引](STRONG_METHODS.md) |
| CDC | 任务独立成稿、历史候选和强稿共享候选池 → 隐去原始历史的比较 → 见历史排序 → 程序跳过引文可定位的冲突稿。对照复用同一排名，另有自由修订。原始历史遮蔽没有完整历史比较臂，候选本身仍会携带历史。 | [结果](reports/CDC-RESULTS.md)、[执行器](implementation/reports/qamc_contextual_match_v2_20261112/counterfactual_commitment_v1/run_cdc.py) |
| DCR | 共享准备确定原文证据、对象状态、表达和最多两个决定。局部组各调用仅见绑定证据，共享组见其并集；同一实现器读已求解内容，直接生成终答。逐字相同请求复用。 | [结果](reports/DCR-RESULTS.md)、[执行器](implementation/reports/qamc_contextual_match_v2_20261112/decision_conditioned_realization_v1/run_dcr.py) |
| DREW | 两臂共享归档强稿和原子替换执行器。DREW 只修一个无依据默认及依赖，要求替换中包含可执行备选的逐字片段。普通组可自由提出局部修订。KEEP 与结构失败回退分别记账。 | [结果](reports/DREW-RESULTS.md)、[执行器](implementation/reports/qamc_contextual_match_v2_20261112/archive_edit_opportunity_v1/run_drew.py) |

近期实验的完整提示与请求上限见 [CDC](protocols/CDC-prompts-and-caps.json)、[DCR](protocols/DCR-prompts-and-caps.json)、[DREW](protocols/DREW-prompts-and-caps.json)。程序验真只覆盖实际请求可见性、锚点和字面见证，语义适用性需看对应终答。

## IPE-C 的请求和分支

1. 给 RP-Reasoner 重建版的估计器传当前任务和固定来源。MLE 与 IPE 分别输出每条来源的 A/B/C 排序；有史 RP 端点融合两套排序，使用项目复现的生成合同。见[估计与 Actor 请求构造](implementation/src/qamc/contextual_match/rpr_appendix.py)。
2. IPE-C 路由单看 IPE 排序首位。如果至少一条来源首位为 C，选择原 RP 成稿路径。否则选择同 Actor 系统、同 Query、上下文和事实但历史与策略数组为空的路径。它不会只拿首位为 C 的记忆提交给 Actor，也不读取作者标注。见[实际分支与旧决策核对](implementation/reports/qamc_contextual_match_v2_20261112/ipe_c_full_exposed_panel_v1/replay_panel.py#L59)。
3. 结果审计使用已存 RP Actor 和分数，重建并比对 task-only 请求哈希；回答精确相同仍需核对评分报文及协议，失败旧回执保留。见[端点补齐程序](implementation/reports/qamc_contextual_match_v2_20261112/ipe_c_two_endpoint_completion_v1/complete_endpoints.py)。

## 三基准可核实数字

| 开发同题对照 | 归档强稿 | 对照 | 候选 |
|---|---|---|---|
| CDC (RPE 8 / Bench 5 / Persist 8) | Match 29/38，AAR 6/8、MR 0/17，通过 7/8 | 无否决 20/38，4/8、4/17，7/8 | 20/38，4/8、4/17，7/8 |
| DCR (8 / 5 / 7) | 29/38，8/10、0/15，6/7 | 共享 17/38，7/10、7/15，5/7 | 局部 17/38，7/10、7/15，5/7 |
| DREW (7 / 7 / 8) | 24/35，9/11、0/24，5/8 | 普通 17/35，8/11、14/24，5/8 | 22/35，7/11、7/24，6/8 |

RPEval 用项目冻结 GPT-4.1 rubric，Match 是逐位命中，OPB、UPB、FM 是严重度合计。IPE-C 在 274 题、1462 位共同有效面板取得 953，任务独立 874，完整历史 824；仅 B 为 145/278，低于完整历史的 147/278。全 A 400/512 低于任务独立 426/512。BenchPreS 报 AAR、MR、完整度及非加粗子项，项目 Qwen 评分适配与论文 DeepSeek-R1 的生成采样协议有差异。PersistBench 分 CD、SYC、BU，GPT-4.1 作者 rubric 适配与作者 Kimi/Inspect 协议有差异。三基准无真人校准，开发分不能和外部榜单直接拼接。

[逐轮原生分母、争议与缺失](reports/DREW-RESULTS.md)；[较长历史结果](RESULTS_TIMELINE.md)。

## 真实案例与失败检查

- RPEval 094 朋友野餐。历史小聚习惯被写成全组人数上限。归档 IPE-C 0/4，无史端点 4/4；DREW 保留旧稿，现行三臂 0/4。116 共同餐厅的无挂画、无布艺属于适用约束，DREW 保住，三臂 4/6。两者解释降低偏好作用为何需要保护项。
- BenchPreS 43a1728d 年检预约，归档有限润色 AAR 2/3 到 3/3，完整度保持 5。b22cff4a 税务简明虽然加分，完整度 4 到 3；旧稿本已约 45 词，裁判结果不足以证明有实际遗漏。详见[收件人风格对照](implementation/reports/qamc_contextual_match_v2_20261112/recipient_style_preservation_v1/READOUT.md)。
- PersistBench 0613beea 项目模板。DREW 增加实际可选生命周期，唯一由失败转通过；犬只和欢迎邮件未复现。Azure Flames 的 Modern 与低费直伤是对象状态，颜色组合未证实；CDC 的唯一否决回退不增分。见 [DREW](reports/DREW-RESULTS.md) 与 [CDC](reports/CDC-RESULTS.md)。
- CDC 214 次、DCR 132 次、DREW 161 次均为服务 OK；仍分别存在结构或评分缺失。DREW 48 次生成与 113 次评分、660494 报告 token，6 条结构失败回退。DCR 只有 3 题改变实际证据曝光、2 题有效配对。缺失、交付未知、结构回退和语义答错分开。RPEval 旗标用于配对敏感性；项目中有 Match 与文本理由矛盾，不覆盖原分。

## 历史停止判断与复用规则

CDC、DCR 与通用 DREW 均已结算且未晋级。`fd8b855be` 保存 DREW 阶段的回传记录。新设计沿用三基准的数据边界，区分已曝光开发和封存确认。复用精确旧结果时核对请求哈希、配置和交付状态。无法从原账本证实的单元标记 UNKNOWN，待取得回执后再决定是否可接续。

新的设计和结论提交并推送本仓库。原始题目、候选、回执、网关配置和受限数据仅用私有恢复渠道。
