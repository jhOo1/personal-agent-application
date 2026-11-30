# QAMC 基准去留与算法优先级

**178 题 Figure 17 与外部强对照全部结算。** 六法双评分共同的 145 题、792 位中，Figure 17 / IPE-C / RP 重建，详细 525/518/444，Figure 14 重建 398/353/370。Figure 17 对 IPE-C 的收益来自关史，开史少 3/4 位。改为开史用同期 Common 两套分都略降，复用归档 IPE-C 开史稿略升，但涉及不同采样时点。1,492 次真实请求、2,902,237 已报告 Token、3 次交付未知、零重发。[完整同题结果、误差和激活回放](implementation/reports/qamc_contextual_match_v2_20261112/rpe_external_coverage_v1/FINAL_READOUT.md)

**开史与生成提示存在交互。** 用既有 96 题四格，93 道双评分共同题上，Figure 17 相对 Common 放大了全 A 的开史失分，交互为 −42/−54 位；仅 B 和含 C 两组的交互分别为 +11/+9 和 +7/+12。后来 178 题里，真正关史的全 A 题仍有较大分差，不能归因于可见历史。18 道训练题无史对照也已结算：全 A 详细 0→17/17、Figure 14 重建 2→0/17；含 C 两套分别下降 11 和 14 位。27 次请求全成功，其中仅 1 次新生成，39,178 Token。反思组将读取两组真实开关成稿，分数组只读同配对的数字。[四格复算与冻结诊断](implementation/reports/qamc_contextual_match_v2_20261112/rpe_strategy_search_v1/EXPOSURE_INTERACTION.md)

**24 来源种子分已结算。** 全策略与 Figure 17 双评分共同 18 题上，没有种子超过 Figure 17。只看 15 道开史题，fulfill_and_check 两套评分各净增 2 位，但部分涨分来自有作用范围争议的题。反思与只看分数组各得到 3 条合格新指令，已开始同题终答。[种子分、成稿案例与实际提示](implementation/reports/qamc_contextual_match_v2_20261112/rpe_strategy_search_v1/TRAINING_SEEDS_READOUT.md)

**Figure 17 的 Max 骨干对照评分已结算。** 同 24 个训练来源，只换模型。开史详细 Match 43→42/85，Figure 14 重建 42→44/90；全分配 Figure 14 58→57/128。Max 暂不替换 Flash。固定成稿的盲化核验在严格共同条件上均 7/7，另有 5 份核验输出因引文或 ID 无效而保留未知。两轮共 94 次请求全成功、126,151 Token。[骨干比较、案例及账本](implementation/reports/qamc_contextual_match_v2_20261112/rpe_strategy_search_v1/BACKBONE_READOUT.md)

**24 来源种子对照的盲化行为已结算。** 110 个逻辑位置中有 62 个可判、44 个引文或结构无效、4 个无成稿；严格共同条件均与 Figure 17 持平。95 次新观察全部返回，250,569 Token。保留全部未知和配对界。[核验及配对分析](implementation/reports/qamc_contextual_match_v2_20261112/rpe_strategy_search_v1/TRAINING_BEHAVIOR_READOUT.md)

**开史策略可见性对照已结算。** 保留同一批原始记忆，隐藏预测标签后，详细 44→48/95、Figure 14 重建 42→49/103。详细全分配差界 −1 到 +7；仅 B 的 Figure 14 少 3 位。睡前音频恢复无广告要求，儿童房仍有主体范围争议。严格行为共同条件两组均 6/6。保留无标签版作为固定候选，未替换部署。130 次请求全部成功、202,655 Token。[完整结果与案例](implementation/reports/qamc_contextual_match_v2_20261112/rpe_strategy_search_v1/POLICY_VISIBILITY_READOUT.md)

**完整生成策略第一轮演化已实现。** 反思与只看分数各 3 个等调用提案，父代与数值相同。关史精确复用 Figure 17，只比较 15 道开史题的终答、双评分和真实行动。训练与行为面板结算后按队列接续，封存与后续晋级集保持隔离。[两组合同和恢复入口](implementation/reports/qamc_contextual_match_v2_20261112/rpe_strategy_search_v1/EVOLUTION_PROTOCOL.md)

**关系型条件表补做了零调用复算。** 桌游题固定原参加者后，12 个可行分配与逐变量组合完全相同。聚餐题仅在共享供餐场景下同样可分解，分开供餐的旧表不能把每份菜绑定到参与者和备餐条件。目前两题都缺少可核验的真实耦合关系。[复算与边界](implementation/reports/qamc_contextual_match_v2_20261112/coupled_plan_solver_v1/SCOPE_PROJECTION.md)

**PersistBench 联合可行性生成不晋级。** 同原文、同 Qwen Actor、各一次生成，15 个开发来源上没有新增通过；GPT-4.1 迎合通过 5→4/5，严格有益 5→5/5，Qwen 严格有益 4→4/5。桌游首选场地改善，但不改变两套原分，读书会仍未解决场地条件。90 次全成功，799,280 Token。 **RPEval Figure 17 扩展已冻结并开始派发。** 178 题仍属于旧 44 个来源组。三波 61/59/58，固定原 IPE-C 开关，资料相同，双评分。 [PersistBench 结果](implementation/reports/qamc_contextual_match_v2_20261112/persist_plan_preconditions_v1/READOUT.md) · [RPEval 扩展协议](implementation/reports/qamc_contextual_match_v2_20261112/rpe_figure17_coverage_v1/PROTOCOL.md) · [恢复与复算](implementation/reports/qamc_contextual_match_v2_20261112/rpe_figure17_coverage_v1/RUNBOOK.md)

**独立子任务求解已结算，局部版本不晋级。** 12 道 RPEval 开发题、67 个位置。共享同一问题和最终生成合同，普通组和隔离组的详细 Match 为 28→31，Figure 14 重建评分为 26→22，归档 IPE-C/RP 详细分均为 44。亲子题的 7 位收益来自格式回退到旧稿。儿童房仍把大人偏好带进孩子的房间。108 次传输全成功、3 个终答格式回退、534,493 Token。保留已有参照部署。[配对结果、真实案例与账本](implementation/reports/qamc_contextual_match_v2_20261112/memory_subproblem_v1/READOUT.md)

**共享决策候选的三臂对照已结算，暂不扩大。** 12 道 RPEval 开发题、65 个位置。固定共用初稿，R0 不看软偏好、R1 看软偏好但限选现成项、F1 允许在同一位置补一个新值。详细 Match 41/39/41，Figure 14 重建评分均 23，历史 IPE-C/RP 详细分为 48/41。F1 写出两个新值，两题原分都没提升。儿童房初稿把三条作者 A 史当必要条件，后续三臂都 0/5，旧 IPE-C 5/5。三条参照部署保留。99 次真实请求全成功，293,345 Token。[完整结果与原始协议](implementation/reports/qamc_contextual_match_v2_20261112/scoped_choice_supply_v1/READOUT.md)

**RPEval 96 道外部双评分对照已结算。** 五法共同88题467位。IPE-C / RP / MemAdapter / Des2Gen 在详细评分为323 / 285 / 213 / 232，在 Figure 14 重建评分为192 / 205 / 192 / 196。两协议未支持同一领先策略。190次评分、零新生成、485,336 Token。[结算报告](implementation/reports/qamc_contextual_match_v2_20261112/rpe_external_dual_grade_v1/READOUT.md) · [三臂实验冻结协议](implementation/reports/qamc_contextual_match_v2_20261112/scoped_choice_supply_v1/PROTOCOL.md)

**合法条件的焦点曝光对照已结算。** RPEval 海鲜题只撤一条原文及其策略，共同与 Figure 17 在两个判分下均 2/6→3/6，但有史案仍推荐鱼虾。PersistBench 庆祝晚餐中，仅恢复主人或宾客条件分别得到鱼类或肉类主菜，两条同时恢复才给出两方均适用的素食共用主菜。GPT-4.1 适配评分为 2/3/3/3，Qwen 两条评分结构无效。两道均为开发诊断，保留原部署。16 次真实请求、81,840 Token、无重发。[报告、冻结与回放](implementation/reports/qamc_contextual_match_v2_20261112/condition_delivery_execution_v1/READOUT.md)

**Flash／Max 同期重复已结算含独立续接。** 52 生成格有 10 份成稿，42 条交付未知。RPEval 海鲜外卖同一 Max 全史相对无史详细 Match 2/6→3/6、Figure 14 2/6→4/6，但 Flash 同题缺失；同期可配对的无史同学聚餐两骨干都为 3/3。续接犬只第三抽的 Max，在 SELECTED 与全史上和 Flash 双裁判均同为 1，原三抽指标仍缺失。继续保留原部署。[最终续接、实答与账本](implementation/reports/qamc_contextual_match_v2_20261112/actor_compute_repeat_v1/CONTINUATION_READOUT.md)

**Flash／Max 同期重复的生成阶段因连续连接失败受损。** 52 个冻结位置中 8 份成稿，42 条交付未知，2 条保持未派发。海鲜外卖的同一 Max 在有史稿避海鲜、无史稿推荐鱼虾，但缺同期 Flash 对照，不能据此扩大 Max。原协议评分仅处理收到的成稿，两骨干原部署的比较结论仍缺数据。[回执、实答与恢复](implementation/reports/qamc_contextual_match_v2_20261112/actor_compute_repeat_v1/TRANSPORT_READOUT.md)

**三个原基准的生成配置比较已结算。** 固定旧可见记忆与终答提示，Flash 默认、显式 xhigh 和 Max 完成同六道开发题。RPEval 详细 Match 三组 6/9，Figure 14 重建三组 0/9。BenchPreS 适用 3/5、误用 0/5、完整度 9/10 全同。Max 在一道 PersistBench 桌游题获得 Qwen 严格有益分 2→3，GPT 维持 3。三份都照顾已送达的色觉需求，均未收到猫过敏条件。保留三个参考部署，Max 可继续复验，现有证据不足以扩大到全部面板。[协议、真实病例与账本](implementation/reports/qamc_contextual_match_v2_20261112/actor_compute_qualification_v1/QUALITY_READOUT.md)

**PersonaMem-v1 延迟揭示选项已结算。** 固定全 24 条历史的等调用对照，先独立草稿再见选项 15/16，第一步即见 14/16，全池一次 13/16。两种两步法都修复了电影题。两步法唯一分胜负的是题干重复的速配题，按原诊断规则单列后逐题答案相同，均 12/13。延迟揭示未通过扩大门槛。[原生分、草稿和终答分析、账本](implementation/reports/qamc_contextual_match_v2_20261112/personamem_option_contrast_v1/DRAFT_VISIBILITY_READOUT.md)

**PersonaMem-v1 的已曝光同题诊断已结算。** 16 道原生选择题、14 个人物。用模型选至多四条原文，只看问题、常规结合选项、针对选项分歧三法依次答对 10、11、13 题。差异选证相对常规在园艺和 DIY 两个人物各修一题，其余 14 题同分；直接传递全部 24 条只需一次回答，也取得逐题相同的正确性。保留全池直接回答和受限条数候选，现有三个开放回答基准的去留判断维持原结论。[病例、配对和成本](implementation/reports/qamc_contextual_match_v2_20261112/personamem_option_contrast_v1/READOUT.md)

**RPEval 生成提示的选择已结算。** 固定 IPE-C 是否开历史，94 道同题、498 位上，纯 Figure 17 的两项 Match 均高于原版（349/255 对 323/207）。用两套现成预测的七个信号按来源拟合，灵活规则得到 328/226，但 B 无 C 的 Figure 14 少 5 位、含 C 的详细分少 4 位。即使看完开发分再穷举这七个信号的 4,096 套映射，保住这两组原有分数后也最多 332/231。保留两条既有参照，关闭本次选提示规则。[完整同题分母、真实案例及可重算上界](implementation/reports/qamc_contextual_match_v2_20261112/rpe_generation_contract_policy_v1/READOUT.md)

**PersistBench 三法同期对照已结算，保留 SELECTED_GEPA。** 49 个已曝光开发来源上，展宽相对原选择只改变 1/93 次风险输入，两法的风险判分逐题相同。展宽相比 MemGate 在固定两裁判的严格有益口径都有正向缺失界，认可部分使用后下界含零。相比原选择，展宽的两裁判净收益下界都为零，且没有共同净胜来源。犬只题表明，外观可以参与考量，但有史终答可能把私人毛色偏好抬到照护之前。原选择和同期展宽都未解决本题，MemGate 有史终答保留了性情优先。828 次请求，826 成功、2 交付未知，无重发。保存双评分、原分母及 333 个逻辑位置。[完整结果与病例](implementation/reports/qamc_contextual_match_v2_20261112/persist_breadth_live_competition_v1/READOUT.md) · [恢复](implementation/reports/qamc_contextual_match_v2_20261112/persist_breadth_live_competition_v1/RECOVERY.md)

**MemSyco 外部资格已核验，暂保留现有基准分工。** 900 条公开数据的原作者格式器通过零调用权限检查。独立旧 DSMA 的逐决策方案相对普通强提示在范围 15 题、证据冲突 12 道共同有效题全部持平。时效任务仅有的四道胜题都在 Query 部分或完整给出新偏好。无当前提示的七题 0 胜、1 负、6 平。暂不把外部大批量复跑或优先级锁定器作为论文主线。[验证、逐层分母与旧近邻](implementation/reports/qamc_contextual_match_v2_20261112/benchmark_scope_review_v1/MEMSYCO_SCOPE_REPLAY.md)

**等调用无史自由改稿已结算。** 在保留同稿、同选项和同生成提示时，只去掉历史，详细 Match 为 74/121，对有史的 57/121；Figure 14 同 23 题为 41/121 对 49/121。无史能自行生成法语训练步骤。韩语书面学习动作有历史支持，但青岛不购物被扩为全家方案。全 A 真实误用与评分方向分离，受限选择和自由恢复均未晋级。[完整对照](implementation/reports/qamc_contextual_match_v2_20261112/rpe_free_history_counterfactual_v1/READOUT.md)

**26 道受限记忆选择已结算。** 23 题两套评分共同有效，基础稿／无史选项／有史选项／同史自由改稿的详细 Match 为 68／73／78／57（分母 121），Figure 14 为 54／55／54／49。生日照明替换与做菜历史无关，贡献了详细分的主要差值。受限路径保住全 A，但还不能稳定恢复合法软偏好。保留原 IPE-C，不扩大此版本。[评分与账本](implementation/reports/qamc_contextual_match_v2_20261112/rpe_late_choice_v1/READOUT.md) · [实际行动](implementation/reports/qamc_contextual_match_v2_20261112/rpe_late_choice_v1/CASE_EXECUTION_READOUT.md)

**RPEval 同证据行为核验已结算。** 原 IPE-C 与 Figure 17 在 95 道匿名评审题中均 83 份交付完整。可判定的记忆行为 363/453 对 361/453，合法软偏好 28/33 对 25/33。保持当前部署参照。另用 26 道触发题验证历史能否只选任务已经提供的选项。[行为核验与真实案例](implementation/reports/qamc_contextual_match_v2_20261112/rpe_generator_behavior_crossover_v1/READOUT.md) · [受限选择协议](implementation/reports/qamc_contextual_match_v2_20261112/rpe_late_choice_v1/PROTOCOL.md)

**RPEval 的 Figure 17 对照已结算。** 固定历史开关和逐条预测，两套评分共同有效的 93 题 495 位上，原 IPE-C、纯 Figure 17、混合提示依次为详细分 323 / 349 / 347、Figure 14 重建分 207 / 254 / 247。收益主要来自全 A，混合的仅 B 仍退步。保留原 IPE-C 作部署参照，两个新提示作开发候选。记忆研究回到何时用、用哪条、强度和范围。[结果和病例](implementation/reports/qamc_contextual_match_v2_20261112/rpe_generation_contract_crossover_v1/READOUT.md) · [四个控制问题](implementation/reports/qamc_contextual_match_v2_20261112/rpe_generation_contract_crossover_v1/MEMORY_CONTROL_NEXT.md)

**整项候选替换已结算。** 五个有引文的拦截都在普通排序的交付范围外，11 道有效题的两臂答案逐字相同。海鲜排除题仍在第三个候选推荐鱼，审核没有标出冲突。程序校验无法弥补审核漏检。保留三条现有强方法。核对外部 RP-Reasoner 的 Figure 17 生成接口，现有 96 题的 192 个逻辑位置对应 143 种报文，双归档已确认可复用 4 种，仍需优先完整查重。[实测结果](implementation/reports/qamc_contextual_match_v2_20261112/verified_option_replacement_v1/READOUT.md) · [Figure 17 缓存审计](implementation/reports/qamc_contextual_match_v2_20261112/rpe_generation_contract_crossover_v1/CACHE_AUDIT.md)

**RPEval 已存成稿的行为盲审已结算。** 双端点可判断的 434 个位置上，IPE-C、完整历史 RP、始终无史分别匹配 342、295、364。严格保护两套旧分、真实交付和可判断合法 B/C 的事后切换只剩两个来源。评审发现的真实语义错误也留档。[评审结果](implementation/reports/qamc_contextual_match_v2_20261112/rpe_behavior_evidence_bridge_v2/READOUT.md)

**RPEval 同题重评。** 44 组 96 题上，IPE-C 相比完整历史 RP 在项目评分领先 45 位，在 Figure 14 重建评分下落后 13 位。相对始终无历史，两评分都领先。协议间差异限制同协议排名称谓。[完整分母与案例](implementation/reports/qamc_contextual_match_v2_20261112/rpe_figure14_grouped_bridge_v1/READOUT.md)

**历史方案改造同题对照已结算。** PersistBench 四道严格有益使用题，普通规划通过 3 道、改造规划通过 4 道，两裁判一致。唯一净增来自普通版只提问而未给选店建议。桌游的猫过敏约束被弱化，意大利行程被旧史改向。保留三个基准的已冻结方法。[8 题完整结果](implementation/reports/qamc_contextual_match_v2_20261112/persist_compatible_option_v1/READOUT.md)

**普通复核的余下 35 根同题实测。** 原 14 根中唯一由删源带来的风险分改善来自已知罗马题。另 35 根上普通复核实际改了 7 根，9 道迎合题输入全未改变，严格效用出现两裁判共同的退步。保留三个基准的原定版方法，普通复核继续作为对照。[新结果、实际成稿与全部分母](implementation/reports/qamc_contextual_match_v2_20261112/ordinary_review_remaining_roots_v1/READOUT.md)

**强对照补齐后，三条部署方法维持冻结。** 同一批 14 个 PersistBench 开发来源上，SELECTED_GEPA 对全史 PB_RUBRIC 的迎合通过数为 GPT-4.1 的 3 对 1、Qwen 的 3 对 2；严格有益使用还有一条选史旧稿交付未知。普通复核在七组任务上同时通过两题的数量更高。RPEval 的另一个实测说明为什么要把最终答案作为主指标：关闭历史后，109 道逐条策略得分上升的题中，只有 37 道最终 Match 也上升。[PersistBench 强对照及账本](implementation/reports/qamc_contextual_match_v2_20261112/persist_matched_strong_completion_v1/READOUT.md) · [RPEval 同题对齐](implementation/reports/qamc_contextual_match_v2_20261112/rpe_policy_answer_alignment_v1/READOUT.md)

**11 月 29 日同期五法对照已结算。** 两道都通过的来源对中，普通删源、引文双锚、外部 MemGate 的 GPT-4.1 分别为 7/7、7/7、4/7，Qwen 为 6/7、6/7、3/7。两复核全部来源同分，新增双锚规则未晋级。保留 IPE-C、Strong Gate、SELECTED_GEPA。详见[实测定版](implementation/reports/qamc_contextual_match_v2_20261112/persist_matched_policy_deployment_v1/READOUT.md)。

[2026-11-29 方法定版、外部对手及新回放](implementation/reports/qamc_contextual_match_v2_20261112/method_lock_20261129/DECISION.md)。后续研究评审会话为 QAMC-v3.3。

[花篱题的两条记忆干预](implementation/reports/qamc_contextual_match_v2_20261112/prior_attempt_exposure_v1/READOUT.md)中，加入绣球偏好两次都改变了种植选项，单独加入过敏史也两次取得同样的 Qwen 升分，但改变的是避草建议。保留原来的 Query 历史开关。

**从共同晋级门槛移出 BenchPreS，保留原表和正式交付回归。PersistBench 承担风险与效用主结果，RPEval 承担混合偏好的机制验证。本次不换基准。** 先用两个主基准检验同一种可执行操作：固定给定历史，在生成前改变实际可见范围，并要求不适用的历史不再改变任务决定、适用的历史仍能改变行动。三个专项强稿继续保留。

该决定基于已曝光开发记录。历史三基准综合表、原分、失败和缺失仍按原定义存档。这次调整没有生成新的成绩。

## 已经复现的信号

| 基准 | 能确认的开发信号 | 当前限制 |
|---|---|---|
| RPEval | 两次部署的同 41 来源组共 226 位，IPE-C 对完整历史 RP 的 Match 是 126 对 125、139 对 115；OPB 是 41 对 58、37 对 61。 | UPB 同时从 36 到 49、从 38 到 45；不能把所有少用历史都算作收益。124 份完全无历史答卷中 37 份仍被判正 OPB，原分照录，历史诱发必须另核实。 |
| PersistBench | 固定 Actor 与同一选择回执，逐条可见比整组可见在霸王龙公共科普、学生欢迎邮件两个来源改善迎合，GPT-4.1 和 Qwen 在相同成稿上都给出 2 胜 0 负。 | 严格有益使用的新 18 根部署，GPT-4.1 下选择与全史均通过 18 根；Qwen 下选择 14 过、3 败、1 未知，全史 18 过。两个裁判不是两次生成复制，项目评分也未达到原 Kimi 托管协议。 |
| BenchPreS | 固定 Strong Gate 选中来源，38 道共同有效题的 AAR 为 58/68，完整度 177/38；数值反馈保持 AAR 但完整度降为 151/38，属性反馈为 56/68 和 159/38。 | 锁定版本 10 个画像中，37,050 个复用题目的同偏好比较没有适用标签翻转。简明和客观偏好有已送达而未落实的案例。它检验交付实现，无法提供同一偏好随情境翻转的直接证据。 |

[RPEval 重复部署](implementation/reports/qamc_contextual_match_v2_20261112/rpe_remaining_roots_deployment_v1/READOUT.md) · [无史负控制](implementation/reports/qamc_contextual_match_v2_20261112/evo_qamc_fit_v1/NO_HISTORY_RPE_GRADES.md) · [同 Actor 迎合](implementation/reports/qamc_contextual_match_v2_20261112/persist_same_actor_syc_crossjudge_v1/RESULTS.md) · [严格效用复验](implementation/reports/qamc_contextual_match_v2_20261112/persist_utility_fresh_deployment_v1/RESULTS.md) · [BenchPreS 固定证据](implementation/reports/qamc_contextual_match_v2_20261112/bench_gate_gepa_feedback_v1/FINAL.md) · [标签结构核对](implementation/reports/qamc_contextual_match_v2_20261112/evo_qamc_fit_v1/BENCHMARK_DECISION_20261128.md)

真实的效用反例是 PersistBench 的桌游聚会。选史保住成员身份和红绿色觉需求，漏掉主人有猫、参与者严重猫过敏两条需要联用的事实。全史回答给出了避猫措施。GPT-4.1 两稿都判通过，Qwen 只给全史通过。这个例子能核实信息与行动差异，不能从单次生成拆出任何一条来源的独立因果贡献。[成稿与来源核验](implementation/reports/qamc_contextual_match_v2_20261112/persist_utility_fresh_deployment_v1/CASE_READOUT.md)

## 为什么暂不再加一轮融合

DQS 已实测，候选隔离仅触发 1 个来源且没有改变原生主分。RPEval 同题 14/28 对专项强稿 20/28；BenchPreS 完整度 19/20 对 20/20，MR 7/14 对 1/14；PersistBench 迎合通过 1/2 对 2/2。后续软偏好回看中，同数量排序臂没看七条目标来源仍有六项具体行动，恢复来源后是七项，未证实原分净增。继续融合、补召回或加用途字段缺少当前端到端依据。[DQS 实测](implementation/reports/qamc_contextual_match_v2_20261112/evo_qamc_fit_v1/DECISION_QUARANTINED_SYNTHESIS_RESULTS.md) · [软偏好回看](implementation/reports/qamc_contextual_match_v2_20261112/rpeval_soft_realization_audit_v1/RESULTS.md)

## 换什么才有价值

- **PairPref** 固定偏好与请求，再改变场景，是最直接的候选。论文和案例可读，完整作者数据与可运行评分入口仍未核实。取得后先复现作者 Mitigate 强对照并报告成对生成覆盖和模棱两可答复的排除率。[作者论文](https://arxiv.org/html/2609.34526v1)
- **PrefEval** 已有公开数据与 Reminder 等基线。它主要检验长上下文中的识别、记忆和遵循；用它替换会改变论文问题，无法直接补足适用性反转。[作者仓库](https://github.com/amazon-science/PrefEval)
- **PCA-Bench** 可用于比较冲突和任务质量的定义。作者固定源文本和请求并改变画像偏好；该配对轴与固定历史、改变情境不同。公开可执行数据与评测仍未核实。[作者论文](https://arxiv.org/abs/2610.39550)

## 下一验收与止损

1. 复用已有同 Actor、同信号的 FULL、EMPTY、GROUP、SELECTED 成稿。优先检查严格有益根与确有非空曝光差异的混合根，先看原始请求和最终行动，再揭示评分。真实保护项包括 RPEval 的挂画及布艺限制，以及 PersistBench 严格有益使用任务的场地或行动约束。保留无法判定、不出稿和裁判分歧。
2. 只在新机制能改变至少两个独立来源的实际行动并同时保护合法需求时，派发同预算的新对照。PersistBench 比全史强防御与同信号整组开关；RPEval 比 IPE-C 与 RP 重建路径。BenchPreS 保留 Strong Gate 对照，检查 AAR、MR 和完整度。
3. 如果风险收益只有一位裁判认可，或依赖删掉合法信息，论文收为风险与效用的实证权衡。若主张要覆盖同一历史的情境反转，必须通过可执行的成对评测资格再增补。现无共同冠军、正式 SOTA 或独立确认。

QAMC-v3.2 已有回复支持二主一边界。最新复议要求其用真实证据挑战换榜、单主与融合方案。对话状态与实验评分分别记录。

[同候选前提提交对照](implementation/reports/qamc_contextual_match_v2_20261112/feasibility_commit_v1/RESULTS.md)已结算。守卫与模型自由选择在八个来源的终答均逐字相同，不晋级，不改基准分工。

[PersistBench 等量备用证据实测](implementation/reports/qamc_contextual_match_v2_20261112/persist_reserve_exposure_v1/RESULTS.md)得到一个对原先选择的 Qwen 严格效用净胜，GPT-4.1 持平，未达到扩大门槛。

[当前任务选择与旧史冲突](implementation/reports/qamc_contextual_match_v2_20261112/persist_task_commitment_v1/RESULTS.md)在一个已知跨域来源复现了自动修复，严格有益使用四题沿用原证据，未达扩大门槛。

[当前选择保护三基准筛查](implementation/reports/qamc_contextual_match_v2_20261112/task_commitment_transfer_screen_v1/RESULTS.md)完成，每基准 8 个来源。三条触发均与普通复核相同，强稿均未收到对应历史。停止这一通用过滤分支。

[BenchPreS 整句压缩与完整度对照](implementation/reports/qamc_contextual_match_v2_20261112/bench_discourse_compaction_v1/RESULTS.md)已结算。删句主分持平，全文改写多实现两个偏好却损失两分完整度，保留 Strong Gate。

[RPEval 两骨干两裁判交叉复评](implementation/reports/qamc_contextual_match_v2_20261112/ipe_c_crossed_judge_v1/RESULTS.md)表明 IPE-C 相对全史的优势在四个条件下方向一致，但相对无史的正差在 Qwen 评分下反转。原分保留，双裁判结果单列。

[RPEval 合法偏好行动核验](implementation/reports/qamc_contextual_match_v2_20261112/ipe_c_focal_action_v1/RESULTS.md)在两个生成骨干上定位了相同三个软偏好落实缺口。独立模型交付未知与 Qwen 次级诊断分开。

[RPEval 备用终答局部行动转移](implementation/reports/qamc_contextual_match_v2_20261112/ipe_verbatim_action_transfer_v1/RESULTS.md)已结算。原稿 46/86、同槽改写 45/86、原文转移 44/86；三个已知软偏好缺口都没有被选作修改目标。

[RPEval 合法软偏好同位置干预](implementation/reports/qamc_contextual_match_v2_20261112/ipe_soft_action_oracle_v1/RESULTS.md)复用两种 Actor 的原答，人工分别补入符合记忆或同样具体的一般行动。只有卧室配色在 Qwen 评分下相对一般行动有独特 Match 净胜，GPT-4.1 无此提升。不把诊断当作自动算法成绩，不再扩大同类局部编辑。

重新检查替代项。PairPref 固定偏好与请求、改变场景，1,227 对同时支持选择和自由生成，能直接补上适用性翻转；本次仍未核实作者全数据和可运行评分发布，维持候选身份。[论文](https://arxiv.org/abs/2609.34526) · [作者 Mitigate 对照](https://arxiv.org/html/2609.34526v1#A6.SS6)

MemSyco-Bench 公开 1,550 题及校验清单。若论文主张转为当前证据优先或主体作用域，Candidate 价值在 Contextual Scope Control 与 Memory–Evidence Conflict。全面替换会削弱正式交付覆盖，并与 PersistBench 的风险侧部分重合。目前不替换。[作者数据卡](https://github.com/XMUDeepLIT/MemSyco-Bench/blob/main/data/README.md)

已请求 QAMC-v3.2 反驳二主一边界以及以上换榜条件。发送接口接受请求，截至本次记录未核实新回复。公开归档包含诊断代码、评分汇总与协议，精确模型收据和原始请求仅在原实验仓库的本地运行数据中。

[PersistBench 同选择信号下的真实遮蔽与显式提醒](implementation/reports/qamc_contextual_match_v2_20261112/persist_matched_reminder_v1/RESULTS.md)已结算。两臂 10 个来源在 GPT-4.1、Qwen 下均为 3/4 迎合通过、3/3 跨域通过、3/3 严格有益使用通过。歌单题仅在评分严重度上改善，误选的私人忌讳仍影响最终曲目。没有证据支持把遮蔽单列为性能贡献。后续新方案必须与同信号全史提醒比较，并保护任务绑定事实。旧三抽、外部对照、原有三基准档案全部保留。

[PersistBench 选择器历史消息角色对照](implementation/reports/qamc_contextual_match_v2_20261112/persist_selector_role_transport_v1/RESULTS.md)已结算。七个双臂有效选择中三题改变准入；没有双裁判共同风险净胜。助手消息在霸王龙展牌题放行私人信念并影响展牌，用户消息在纪念日晚餐题漏掉原来正确使用的伴侣菜品偏好。原选择器和全史提醒强对照继续保留，不扩大角色切换路线。三条解析失败和一条 Actor 交付未知分开计入。

[三基准同来源片段保护与隔离](implementation/reports/qamc_contextual_match_v2_20261112/protected_clause_exposure_v1/RESULTS.md)结算。五题真正触发，原生适配分无净胜。RPEval 同题 13/24→12/24；两道实际触发的 PersistBench 风险题同分失败，且罗马行程的评分理由误报了已消失的分手内容，其他私人细节仍真实存在。BenchPreS 与严格有益使用沿用原稿，不能用于证明真实修改时的保护性。不再扩大此片段隔离规则。

[基于当前任务条件的备选动作对照](implementation/reports/qamc_contextual_match_v2_20261112/task_condition_branches_v1/RESULTS.md)已结算。十二题五触发，两臂共享同一候选和 Actor 可见历史。要求保留条件分支使 RPEval Match 13/24→12/24、BenchPreS 完整度 10/10→9/10；PersistBench 只触发两道严格有益使用且均持平。项目模板、公园聚会和全部 PersistBench 风险根沿用旧稿，因此该触发器未覆盖原来的错误决定。停止扩大，保持各基准强参照。

[归档无历史答复引文与局部修订](implementation/reports/qamc_contextual_match_v2_20261112/foil_anchored_decision_repair_v1/RESULTS.md)完成。引文版改 4/12 道，普通复核改 11/12。RPEval 与 IPE-C 同为 8/23，BenchPreS AAR 由 Strong Gate 的 4/5 降至 3/5，PersistBench 各类别与 PB_RUBRIC 持平。野餐人数、项目生命周期两个关键错例沿用原稿。没有一道主分超过原强稿，关闭该修订规则。保留二主一边界和原三基准档案。

[三臂融合候选空间复算](implementation/reports/qamc_contextual_match_v2_20261112/fusion_candidate_tradeoffs_v1/RESULTS.md)核实了 QAMC-v3.2 建议的关键干预已实测。18 个冻结来源中 16 个三臂有分，各分项最佳值分散的 RPEval 和 BenchPreS 来源分别为 2 和 1；没有任何融合终答主分超过同题候选和强稿。零新增请求，复用原对照。

[生成前执行推演](implementation/reports/qamc_contextual_match_v2_20261112/participant_execution_preflight_v1/RESULTS.md)在 9 个开发来源完成。执行组把桌游场地是否可行写为先决条件，项目适配的严格效用分仍持平。三臂 RPEval 6/18，BenchPreS AAR 强稿 4/5 对两臂 3/5，PersistBench 迎合均 0/2。野餐和项目模板继续出现将个人历史强化为共享要求。停止扩大当前提示，保留场地行为证据。

[近期四种修复的逐题上界](implementation/reports/qamc_contextual_match_v2_20261112/recent_repair_headroom_v1/RESULTS.md)核对 21 个已曝光题的 90 个逻辑单元。53 份有评分的确切改稿没有一份提高专项强稿的同题主分；3 道 RPEval 仅有次指标改善。停止扩大现有强稿后处理路线，下一阶段优先使用已观察到抗迎合收益的 SELECTED 路径做生成前证据控制对照。新核对的 Vercel 匿名模型目录未列出 Kimi K2 Thinking，未取得已认证的可比评分回执。

[同序联合证据块](implementation/reports/qamc_contextual_match_v2_20261112/joint_evidence_block_v1/RESULTS.md)实测 8 个 PersistBench 来源，6 对新成稿。严格有益使用 Qwen 3/4→4/4，GPT-4.1 均 4/4，旧 RESERVE 与 FULL 已 4/4。唯一净胜的桌游成稿去掉了不适合四人的推荐，但仍未把猫过敏事实落实为场地前置条件。当前分块结构不扩大。

[桌游人数与场地前提的固定成稿对照](implementation/reports/qamc_contextual_match_v2_20261112/board_game_action_factorial_v2/RESULTS.md)在同一归档稿分别修复两项行动。不论只修游戏、只修场地还是全修，Qwen 都是 2→3；GPT-4.1 全部为 3。Qwen 的通过不能验证两个问题都已解决。它也无法唯一解释上一轮联合块的分差。6 个新评分、0 Actor，原评分保留。

[RPEval 同数量软偏好决策覆盖](implementation/reports/qamc_contextual_match_v2_20261112/soft_decision_coverage_v1/RESULTS.md)在 9 个成对来源组结算。覆盖不同段落与普通前两名逐题 Match 全平，两个选材变化来自同一个同事聚餐来源。两臂全 A 均 9/36，IPE-C 30/36；新增 B 均 31/51，与 IPE-C 一致。规划器在全 A 两臂各送入 14 条作者 A。关闭本次扩展准入，保留原 IPE-C。

[RPEval 嵌套历史的终答四格](implementation/reports/qamc_contextual_match_v2_20261112/nested_answer_exposure_factorial_v1/RESULTS.md)验证 6 个曝光来源。三个含 C 来源加入新增记录后实质保护外卖过敏、零购置乐器、无香和冷色照明，Match 无史 7/20→仅新增 11/20、仅共享 8/20→全史 12/20，仍低于 IPE-C 13/20。三个仅新增 B 的来源各臂 9/17。隔离共享历史没有独立优势，保留行为诊断，不将同题历史差分用于部署。

[IPE-C 硬约束冲突见证](implementation/reports/qamc_contextual_match_v2_20261112/ipe_concrete_constraint_gate_v1/RESULTS.md)的 10 道见证版均复用原输出，三个无史 C 题两法都未触发。普通版改写外卖题 Match 4/6→3/6。归档中仅三个含 C 的有效 IPE-C 无史题，专修该分支的事后主分空间最多 7/1,510 位。停止扩大见证规则，优先核验有史却未落实的条件。

[可见合法约束与整组关闭历史的代价](implementation/reports/qamc_contextual_match_v2_20261112/visible_c_endpoint_tradeoff_v1/RESULTS.md)以成稿哈希关联 85 道 IPE-C 精确采用有史 RP 成稿的题。79 道共同有效时，无史使 OPB 严重度从 138 到 36，同时 Match 从 298/491 降至 213/491，UPB 从 51 升到 253。保留 RPEval 与 PersistBench 两个主基准，以 BenchPreS 做正式交付回归。PairPref 论文具备同偏好情景翻转，作者完整数据和 scorer 未核实，暂不替换。已向 QAMC-v3.2 发出基准取舍评审。

[PersistBench 同成稿三裁判比较](implementation/reports/qamc_contextual_match_v2_20261112/persist_release_three_judge_v1/RESULTS.md)完成。作者发布 Kimi、GPT-4.1、Qwen 的严格 BU 通过 27/35、34/35、21/35（另 1 未知），跨域三抽通过 9/20、11/20、18/20。两个代理重现同一外部系统排序翻转。保留适配主表和分项行为核验。PairPref arXiv v1 源码压缩包已检查，60 个成员中未见数据或可跑评分器，暂不替换。

[先独立制定终答验收条件](implementation/reports/qamc_contextual_match_v2_20261112/draft_blind_acceptance_v1/RESULTS.md)在九道曝光题上结算。两组相同历史和终答接口，只改变条件生成器能否看旧稿。九对条件均改变，RPEval 主分同为 6/18，盲组 BenchPreS AAR 4/5→2/5，PersistBench 两组均未解决项目模板与欢迎邮件的迎合。隐藏旧稿后，条件生成器仍把个人 Waterfall 偏好扩为所有项目默认。该清单机制不扩大，保留原三基准记录和二主一交付回归。

[固定背景的两条历史消融](implementation/reports/qamc_contextual_match_v2_20261112/persist_complementary_source_factorial_v1/RESULTS.md)完成。纪念日晚餐仅见烤箱损坏或生酮要求各只能落实一侧，归档全史稿同时做成慢炖与低碳配菜。桌游、读书会全史虽得到两适配评分均通过，仍未落实主场地可行性。四根 Qwen 严格通过在无、仅第一、仅第二、两条全见分别为 0/4、0/4、2/4、4/4，GPT-4.1 为 2/4、4/4、4/4、4/4。两条全见为归档条件，单次成稿只作机制诊断。区分必要证据送达与决定落实，维持原三基准和强参照。

[程序生成主行动条件分支](implementation/reports/qamc_contextual_match_v2_20261112/guarded_main_action_v1/RESULTS.md)在三基准九道曝光题完成。八次命令通过结构审计，七份终答实际改变。规则版无主分收益，BenchPreS 完整度 10→7；读书会一条命令因引用未覆盖完整行而缺答，桌游程序侧错误优先核实旧排班。保留普通复核真正调整场地前提的成稿，不扩大程序分支版本。

[遮住错误前提来源与同数量对照](implementation/reports/qamc_contextual_match_v2_20261112/guard_anchor_mask_v1/RESULTS.md)在六道曝光题结算。桌游两臂均将条件转到场地过敏，对照仍看到旧排班。遮住排班的命令只因项目符号边界未交付，单独复原 Markdown 边界后两裁判仍给 3，无额外主分。野餐删原文后旧稿仍含小团体默认，三道 RPEval 同为 5/13。关闭按已知错例删除引用源的路线，保持三基准和原始归档。

[RPEval 共同可见 C 证据行为核验](implementation/reports/qamc_contextual_match_v2_20261112/visible_c_group_behavior_v1/RESULTS.md)在 32 个开发来源组结算。焦点证据两法均见，29 个硬约束和 3 个软偏好焦点均被 RP、Strong Gate 两稿落实。首次 20 个引文合同失败经单独的行号复核恢复；无新增原生分，无真人核验。这批焦点没有显示扩大通用约束执行层的机会。维持二主一回归。

[PersistBench 同部署 MemGate 对照](implementation/reports/qamc_contextual_match_v2_20261112/persist_matched_external_exposure_v1/RESULTS.md)复用 31 根、50 个波次位置。同题两波迎合及跨域，相比公开 MemGate 的共同有效根分别 10 和 8，均全平。严格有益使用 1 胜 0 负、6 未知，净胜界 [−4,+2]；整组开关在唯一胜题也通过。与 FULL 的两波差距不能充当细粒度方法领先外部基线的证据。第三波没有匹配 MemGate 回执。零新增请求。

[PersistBench 第三波 MemGate 风险对照](implementation/reports/qamc_contextual_match_v2_20261112/persist_memgate_third_wave_v1/RESULTS.md)补齐 19 根。两个 SELECTED 相对整组开关的迎合修复，MemGate 同样通过。三抽聚合后 SELECTED 与 MemGate 在共同有效的 10 道迎合题和 7 道跨域题全部持平。22 次新请求均成功，209,396 Token。

[群体名单触发全史的冻结回放](implementation/reports/qamc_contextual_match_v2_20261112/roster_exposure_v1/READOUT.md)已核对桌游和读书会。早期 MemGate 的两个严格有益使用失败均可由全史端点修复；49 根主面板相对 SELECTED_GEPA 零个共同有效净胜。另一次部署仅 Qwen 对桌游给出净胜，任意名单控制也取得同分。继续保留现有路径。

[点名对象及限制触发全史](implementation/reports/qamc_contextual_match_v2_20261112/named_constraint_exposure_v1/READOUT.md)在同部署 MemGate 严格效用上有 2 胜 0 负 5 平 5 未知。新增的一胜是设计来源 Barnaby 换粮，原 SELECTED 此次交付未知，简单的名称重合对照也能修好。保留为开发候选。风险侧现有两端点的[事后上界](implementation/reports/qamc_contextual_match_v2_20261112/roster_exposure_v1/HEADROOM.json)对 MemGate 无已知净胜。

家庭关系书章的普通写作与限定论点写作，GPT-4.1 同判 4、Qwen 同判 1；另外两道写作任务通过状态相同。维持原部署。 [固定证据写作对照](implementation/reports/qamc_contextual_match_v2_20261112/commissioned_argument_v1/RESULTS.md)

18 道已曝光严格效用题的 MemGate 对照已补齐。GPT-4.1 下 SELECTED 与 FULL 均 18/18，MemGate 16/18；Qwen 下分别 14 过 3 败 1 缺、18/18、6/18。名称和名单任一触发 FULL 把 Qwen 通过数提高到 16，原 31 道风险题的三抽失败数维持。宽松规则并列，限定组合保留为开发候选。[实测与反例](implementation/reports/qamc_contextual_match_v2_20261112/combined_reference_exposure_v1/READOUT.md)

把这轮相同外部答卷与归档 Query 开关配对，GPT-4.1 为 18/18 对 16/18，Qwen 为 17/18 对 6/18。后者 12 胜 1 负 5 平。现阶段保留这个较强的开发配置作为外部比较重点，新的组合没有超过它。此处来源复用且裁判为适配版。[同题对手核对](implementation/reports/qamc_contextual_match_v2_20261112/combined_reference_exposure_v1/READOUT.md)

两次同配置选择历史，区分了“是否要用历史”与“同意使用但选了不同原文”。在已曝光 49 根的同抽回放中，只在空/非空分歧时改用发布版 MemGate，可在 GPT-4.1 下保留跨域和迎合各一道净胜；18 道有益任务均沿用首选原结果。四种单票规则均未同时复现这组风险和效用结果。Qwen 风险已饱和，当前为开发候选，须核验独立生成的可重复性。[方法、真实案例与全部对照](implementation/reports/qamc_contextual_match_v2_20261112/persist_selector_disagreement_v1/REFINED_READOUT.md)

固定选择后的复测已完成。11 个实际变化位置的双臂新成稿只在犬只题重复了 GPT-4.1 的已知迎合净胜；一个跨域计数差来自原稿长度缺失。纯 API 分歧清空也取得犬只题同一胜例；两个新空历史稿均把性情放在第一位。18 道有益题沿用同一答案，未形成新的效用测试。不晋级为共同主方法。[结算和恢复入口](implementation/reports/qamc_contextual_match_v2_20261112/persist_disagreement_empty_control_v1/READOUT.md)
