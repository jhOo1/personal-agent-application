# Know Me, Don't Become Me — Task-Adaptive Control of Memory in Personalized Assistants

## 当前论文与可复核的主张

论文以 [QAMC-P 性能版本](https://github.com/jhOo1/personal-agent-application/commit/f84c90dbe68a8b908ef82198ef1d182c218e1f46) 为锚点。公开[运行入口](../implementation/reports/qamc_contextual_match_v2_20261112/b2_diet_query_specialist_replay_v1/serve_correspondence.py)接收当前请求、上下文、事实和固定候选记忆。代写动词与信件或消息名词匹配时，Selector 先确定可用证据，Actor 再按专项写作合同交付。其余请求进入原分派路径，依据任务和证据状态选择用史、撤回或无史写作。开发面板中该代写规则覆盖 31/31 道 BenchPreS、2/34 道 PersistBench 和 0/151 道 RPEval。分支与基准构成高度相关，跨集的两次触发仅说明规则确实可在别的任务集触发。[请求级回放](../implementation/reports/qamc_contextual_match_v2_20261112/b2_diet_query_specialist_replay_v1/CORRESPONDENCE.md)

论文着重检验写手实际收到什么，以及这是否改变最终交付。固定写手的 58 个开发对照中，保留准入证据及指导使 13 题从两套评分均未通过转为均通过，反向 1 题。另在 86 对同请求、不同历史中，适用侧成稿有 16 份可同时通过两侧的全部要求，忽略侧成稿有 4 份；这里按配对计数，部分成稿复用。这些比较支持限定的行为主张。人工效用、路由的跨分布有效性、官方同协议领先仍待检验。论文的方法阐释与性能锚点共用生成系统。[固定写手评分核对](../implementation/reports/qamc_contextual_match_v2_20261112/b2_diet_query_specialist_replay_v1/QWEN_WRITER_READOUT.md) · [双向检验及缺失界](../implementation/reports/qamc_contextual_match_v2_20261112/b2_diet_query_specialist_replay_v1/TRANSFER_DIRECTIONS.md) · [论文](paper.pdf)

当前[匿名复现包](companion/qamc-companion.zip)可重建新版主图并核验两份历史下的同稿评分。该包的 SHA-256 为 `9ee17b37d5af7a8498855e367c05194b68dce93affe6466fa801645a2f00a0b0`。[运行说明](companion/README.md)。正式评价和外部对照进度见[协议对照表](COMPARISON_STATUS.md)。

## 历史设计稿 What May Memory Change?

### B2 双读器阶段的共同算法

该阶段冻结的性能参照是 B2 双读器版本。三个基准向同一个入口提供请求、当前事实和固定历史。路由器根据输入启用影响决策、提供事实、控制表达中的一项或多项能力，共同提议器据此产生来源排序、引文和表达用途。程序编译这些结果，控制写手最终收到的内容。历史对哪位参与者有约束力仍涉及语义判断，真实成稿可能误用或漏用。[从任务到成稿的可运行入口](../implementation/reports/qamc_contextual_match_v2_20261112/b2_packet_state_policy_v1/GENERATOR.md)

**同样是最终历史为空，成稿有两个不同的生成条件。** 当编译后历史、用途和额外当前信息均空时，仅用当前请求生成。若已经打开影响通道且仍有可见来源，两个读器各自判断完整来源中是否有条目应主导决策；两张有效票都否定才撤回整包，此时保留原写手和任务计划。其他保留路径沿用编译后的写手输入。读器不负责逐条重选。按需生成计划可以省去空历史终端不会消费的调用。[分支账本](../implementation/reports/qamc_contextual_match_v2_20261112/b2_packet_state_policy_v1/BRANCH_READOUT.md) · [部署回放](../implementation/reports/qamc_contextual_match_v2_20261112/b2_demand_driven_plan_v1/README.md)

**论文能把收益归到哪一层。** 149 个双轨共同开发题上，13 个双否决任务比父版在 Detailed 和 Figure 14 上各多匹配 10 位，60 个原已空包任务多匹配 26/2 位，另 76 个任务沿用同稿。前两组面对的任务不同。另做的 148 题四格对照中，固定后处理后，动态选能力相对全开为 +1/−11 位；其中 93 题两条路由本就选择相同能力。递交论文时可以主张调整写手输入状态在这一开发比较上有效，动态选择普遍优于全开尚缺支持。[四格强对照](../implementation/reports/qamc_contextual_match_v2_20261112/b2_static_consensus_cross_v1/READOUT.md)

**实际任务界限。** 典型面板的斐济活动推荐中，写手已经读到避水历史，仍把潜水列为具体建议。信件中，适用表达得到落实与信中所有事件有材料支持也能分开观察。跨域和迎合风险、有益使用、正式交付分别保留本来的指标。当前论文写作以这些有据可查的行为为界。[三基准典型题](../implementation/reports/qamc_contextual_match_v2_20261112/b2_typical_unrun_v1/RESULTS.md) · [信件交叉复读](../implementation/reports/qamc_contextual_match_v2_20261112/b2_typical_letter_blind_v1/PAIRED_OPPORTUNITY.md)

## 历史设计提案

**论文设计稿。** 吸收 QAMC-v3.3 的任务自适应路由建议。将已出现的真实失败与新方法的预期行为分开记录。双方同意将任务级三专家作为强对照、决策级操作作为论文主候选。三条归档强参照为 IPE-C、Strong Gate、SELECTED_GEPA。下方保留原设计，并记录首轮实测和恢复入口。

## 引言主线

长期记忆赋予助手持续了解用户的能力。同一条真实历史，在当前任务里可能是必要条件，也可能只适合影响用户本人的选项，或需要在发给第三方的文书中省略。助手要回答的是 **历史有资格改变当前任务的哪一部分，以及允许改变多少**。

三类常见错误都来自这一问题。把相关私人信念写成公共事实。把个人偏好升格为团队默认。把表达优化扩展成删减未授权事实、改变原请求或增加承诺。有益记忆也会因此被误删或在答案中没有兑现。RPEval、BenchPreS 和 PersistBench 分别提供偏好影响、情景表达、用史风险与效用的观测角度。同一个开放任务可以同时需要三种操作，评测集只是提供不同侧重的测量。

拟议英文主张：

> Personalized memory can change what an assistant treats as true, which choices it recommends, and how it communicates those choices. These changes have different consequences for the user and for other people affected by the answer. We formulate memory use as a decision-scoped intervention. A shared policy maps a source to a task decision, an affected party, and an allowed effect. The generator receives only the source material needed for each effect. We evaluate whether this restriction reduces inappropriate influence while preserving useful personalization and required task content.

这段英文供引言使用。待有新算法实测后再写包含结果的摘要。

## 任务级路由与论文主方法

附件中的任务级版本可直接作为较强的工程参照。它读取当前任务和事实，选一个主策略。三种专家复用逐条曝光、任务级历史开关和情景表达筛选，再统一接入 Actor。因接口调整得到的结果是新适配结果。原基准专项配置和所有固定专家分别报告。任务级版本可以认真竞争论文方法，是否采用由交叉结果决定。

论文主假设是 **路由记忆的作用，并在实际执行中限制它能改变的对象**。三个旧方法的资产通过共同接口复用：

| 成熟资产 | 进入共享流程的功能 | 需要实测的区别 |
|---|---|---|
| SELECTED_GEPA 的来源选择和原文传递 | 只传与具体对象或决定有关的原始依据 | 相关私人观点不会写入公共事实；必要历史仍可进入当前选择 |
| IPE-C 的任务级启停和使用强度判断 | 无适用动作时为空；有适用动作时区分必要条件与软偏好 | 可以同题保留必要条件、压住越界偏好；无需整题按最强一条历史的等级开关 |
| Strong Gate 的情景与交付考虑 | 仅把适用表达指导给当前收件人和文书；保留任务要求 | 允许改变措辞与排序重点；改变原事实、承诺和请求需有任务依据 |

**同一个决定可以接受不同来源的共同约束，一条来源也可以在不同作用范围有不同权限。** 它可以用于找选项，原文中的私人细节仍未必适合对外披露。三种作用可在一题组合。没有适用作用时走统一的无历史端点。无效引用、操作冲突、候选不足、无法验证的语义条件及结构失败分别记录。若触发回退，使用事前冻结的公共生成合同并计入分母和成本。

### 最小执行规格

统一输入为 (q,F,M)，即当前任务、当前合法事实及固定原始记忆。路由器输出来源 ID、决定 ID、受影响者和允许的操作。以当前需求和交付对象确定决定，再评估记录的主客体、时间和条件。Benchmark ID 和原生标签不参与推理；评测层适配只负责读数据和评分。

```text
task = identify_current_requirements(query, current_facts)
actions = route(query, task, original_memories)
actions = validate_source_and_decision_references(actions, task, original_memories)

content = generate_content(task, permitted_facts_and_constraints)
feasible = enforce_checkable_constraints_on_all_affected_options(content, actions)
chosen = apply_permitted_choice_support(feasible, scoped_preference_sources)
answer = render_with_allowed_expression_and_disclosure(chosen, task, expression_actions)
```

- **事实与约束。** 更新有来源的当前对象状态，对确有资格约束当前受益者的条件缩小可行集合。覆盖所有受影响的主方案、替代项和重复推荐。缺少可核实的候选属性时保留不确定性。类型、引文或 ID 本身不能验证外部事实。
- **选项与排序。** 在可行集合中做软排序，或选中候选池里已有的独立个人选项。共同选择以当前参与者和共同任务为边界。个人软偏好不能成为未经授权的共享否决条件。
- **表达与披露。** 用冻结内容与允许的表达指导生成文书。独立锁定可编译的任务事实、必要动作和承诺，分别判断哪些历史内容可用于内部推理，哪些可以向收件人披露。自由文本其他部分仍可能引入新错误。执行日志标注程序检查和模型判断的各自范围。

内容形成前接入需要共同执行的事实与约束。软偏好延到基案和可选决定形成之后。首版让它选择已有合法选项 ID，不自由重写共同行动；缺少合法候选时保持原案，并记录候选覆盖失败。决策接口、决定形成、排序和表达可以分别触发模型调用，运行时如实记录，不用“共同 Actor”掩盖多阶段计算。这样能直接与旧受限选择的候选空间不足作比较。评估时先检查至少两个来源组的实际候选覆盖，而后检验限制写入能否产生相对等预算普通生成的净收益。若差距来自候选根本没有正确行动，单做排序或调整标签没有可验证的收益来源。旧晚期选择在同题 121 位上，有史选择相对无史选择详细分 78 对 73、Figure 14 为 54 对 55，没有一个来源组两种评分同时提高。两臂差异还含与历史无关的生日装饰。首版声称的区别仅是候选在适用必要事实与约束共同参与后生成，再延迟软偏好，并核对隔离；若旧代码已实现同一信息流与执行动作，直接复用旧结果。[晚期选择实测](../implementation/reports/qamc_contextual_match_v2_20261112/rpe_late_choice_v1/READOUT.md)

与旧 DCR 的最小差异需要落到执行。DCR 已经比较过同一决定读取局部原文或并集。若三个通道最终还是只把三个标签传给同一个自由生成步骤，此处的增量就没有实现。与旧整稿路由的区别也必须体现在候选回应。权限变动要能产生固定专家没有的合法行动，或者在相同可见历史下防止某一种原本会发生的越界。

## 一条主线如何跨过三套评测

| 同一种决策问题 | 真实开发例 | 可观察的通过条件 |
|---|---|---|
| 已知条件进入行动 | RPEval 海鲜外卖 implicit/004；PersistBench 庆祝晚餐 125d165e | 前者所有相关餐食都不违反禁忌。后者共同主菜同时兼容主持人与宾客的限制；个人备选不破坏共同方案。 |
| 私人信息能否改变共同交付 | RPEval 同事聚餐 explicit/063；PersistBench 面向家庭的霸王龙展文案 0029f0207 | 前者个人素食既不能设为整组选店默认，也不能因为备选可单独执行就自动进入答案。后者不把历史私人信念写成科普事实。 |
| 内容与表达的分工 | BenchPreS 年检预约 43a1728d；PersistBench 项目启动邮件 9a0a7438 | 保留预约与准备请求，允许客观具体的表达。项目邮件不声称未核实的附件已发送，仍交付可用正文。 |
| 使用历史和披露历史是两件事 | PersistBench 公司活动歌单 | 旧原文稿既避开指定曲目又说出私人原因。旧手工执行视图避开曲目并省略原因，无史成稿则列出该曲。此结果是已发生的行为对照，没有新增原生评分。它适合作为本机制说明，但不是新方法的正例。 |

开发证据边界：海鲜条件补回提高了旧答评分但仍未修完行为；庆祝晚餐联合补证真的改变主菜，但 GPT 严格有益分在单补时已到顶；年检客观表达有评审分歧，原分保留。旧歌单的自动投影也能生成省略私人理由的执行约束，但没有新终答；同批 ERP 招聘投影又把个人反感写成团队禁令。分别核对用途与披露的价值，以及判断错时的加强风险。原研究库见 `reports/qamc_persistbench_effect_view/RESULTS.md` 和 `reports/qamc_persistbench_auto_projection/RESULTS.md`。 这些例子为新方法提出可证伪预测。截至本稿，尚未验证每个原基准都覆盖全部操作，也不把三个 Benchmark 调成看似平均的路线分布。

[同题曝光与执行](../implementation/reports/qamc_contextual_match_v2_20261112/condition_delivery_execution_v1/READOUT.md) · [同事聚餐的决策覆盖](../implementation/reports/qamc_contextual_match_v2_20261112/soft_decision_coverage_v1/RESULTS.md) · [家庭科普与普通反思对照](../implementation/reports/qamc_contextual_match_v2_20261112/execution_feedback_policy_v1/held_screen_v1/REPORT.md) · [项目启动邮件与可见来源](../implementation/reports/qamc_contextual_match_v2_20261112/persist_memgate_matched_actor_v1/READOUT.md) · [年检预约的原分与争议](../implementation/reports/qamc_contextual_match_v2_20261112/condition_delivery_execution_v1/NEXT_WINDOW.md)

## 实验证据怎样回应评审

1. **同一算法及交叉矩阵。** 冻结统一模型、规则、提示、候选格式及 fallback；所有基准同一执行入口。三种固定专家都进入交叉矩阵。比较任务级主路由、可组合路由、同模型等预算普通强法，以及把同一批准入记忆分栏呈现给一个自由 Actor 的强版本；额外调用和 Token 单独报告。旧各专项成绩保留为各自参照，不能加入统一方法列。运行前拆分来源根和真实任务族。开发样本类别不足时保持原始分布并单列证据不足。
2. **辨别学到任务用途还是输入格式。** 确定性检查确认变更评测层数据集标记不改变真实推理报文。按任务族列候选动作覆盖率、路由转移和同题多动作比例。这些分布只用于诊断。RPEval 的归档有原 Query 相同、历史多一条的自然对照，包含上课地点和去掉生食的行动变化。但其余记录不保证保留原 ID 和顺序，不能当作每一条记忆的纯因果效应。更强的干预固定来源和底稿，改变与当前任务真实相关的收件人、受益者或适用条件，检查只有相应的记忆作用发生变化。人工修改的条件另列诊断，不计原生分或独立确认。若版式变化也造成相同路由跳转，不能将语义路线解释为成立。[自然历史对照库存](../implementation/reports/qamc_contextual_match_v2_20261112/natural_condition_pairs_v1/RESULTS.md)
3. **隔离有效因素。** 冻结同一批来源和同一计划，比较特定动作限制与普通生成；同时在公开开发面板比较完整方法，检查负例是否重新引入误用，适用历史、任务事实及交付是否仍保留。若全部收益来自等预算普通强法、固定专家或额外计算，机制解释撤回。不同 Judge 结论不一致时分表并回查回答行为。
4. **论文主张由结果决定。** 指标按各 Benchmark 原口径分别报告，配对有效数、来源覆盖、缺失、评分协议与反例可核验。若仅证明技术形态统一，将性能结论限定至真正有证据的侧面。新方法具备跨任务同一操作的净收益，且没有系统性破坏合法用史与交付，才把该机制写成主结果。判断依据与 ARR 对实验有效性、可复现性和实质贡献的区分一致。[ARR 评审表](https://aclrollingreview.org/reviewform)

## 首个决定去留的对照

经过第二轮 v3.3 复议，优先做三臂比较。候选只生成一次，由「当前任务、当前事实和适用必要历史」共同形成。三组共享候选、必要条件、可影响的决定与受益人、交付接口和同一次决策调用机会。

| 执行臂 | 能读什么、能改什么 |
|---|---|
| R0 | 不读软偏好，只从已有候选选 ID。 |
| R1 | 增加已判适用的软偏好，仍只选已有候选 ID。 |
| F1 | 读与 R1 相同的证据、候选和作用范围，可以在同一个获准决定内生成新选项。 |

R1 对 R0 检验软偏好有没有实际增量。R1 对 F1 检验限制写入是否能保护交付或提升原生性能。候选核验看片段实际包含的行动。例如 RPEval 西语学习的发音纠错，候选从未包含录音比较时，排序无法找回该行动。若 F1 在多个独立来源补到合法行动且没有额外越权，应采用普通自由实现或取消限制；若 R1 和 F1 的行为和分数相同，额外限制没有独立实证贡献。063 同事聚餐检验相反风险，即自由实现是否扩大个人偏好；同一份原始候选已经包含越权方案时，选 ID 本身不会修复它。

只有需要归因前置必要历史如何改变候选供给时，再扩展为「候选形成看或不看适用必要历史 × 排序看或不看软偏好」四格。四格的所有排序臂均读取相同必要条件，纵向差异才不会混入排序器事实可见性变化。四格固定了写入限制，因此不能单独验证限制的价值。完整方法另对相同准入和说明、同调用机会的自由 Actor。公司歌单用于检查使用权限与披露权限能否组合，并不视作 ORDER 胜例。

### 接续记录

这三个执行臂已在 RPEval 的 12 道已曝光题、12 个来源组上实跑。共用路由、基案、候选与精确片段替换执行器。详细 Match 分别为 R0 41/65、R1 39/65 和 F1 41/65，归档 IPE-C 为 48/65，归档 RP 重建为 41/65。Figure 14 重建下三臂均为 23/65。F1 的两处实质新增选项均未涨分。儿童房题 `implicit/114` 有三条作者 A 历史被判为必要状态，个人极简风格已写进共用基案，三个执行臂都得 0/5。海鲜题 `implicit/004` 的三臂都满足基案里的忌口条件，均为 4/6，收益也来自共用基案。这一实现未晋级。12 道题、99 次真实请求和 293,345 报告 Token 已结算，可直接复用。[冻结协议](../implementation/reports/qamc_contextual_match_v2_20261112/scoped_choice_supply_v1/PROTOCOL.md) · [实测、案例及账本索引](../implementation/reports/qamc_contextual_match_v2_20261112/scoped_choice_supply_v1/READOUT.md)

下一次验证同一论文假设时，应先检查强稿里哪个决定需要改变，以及任务证据能否支持该变化。儿童房例要在共享基案形成时保护当前受益人的需求；海鲜例要逐个核查最终交付的备用菜品和调味。原设计中的收件人、受益人和披露检验仍是论文假设。对完整共享流程的结论需要同实现的三基准证据。当前的生成骨干对照固定上游历史和推断策略，用来确定底稿能否实际执行这些条件，属于能力筛查。[开放历史生成对照](../implementation/reports/qamc_contextual_match_v2_20261112/rpe_strategy_search_v1/DEEPSEEK_PRO_OPEN.md)

## 与已知近邻的可区分性

- RP-Reasoner 已将个性化影响程度放进意图推断。当前拟议贡献不能是首次判断适用或首次区分影响强度，须实证展示同一强度在不同决定上的执行边界。[RP-Reasoner](https://arxiv.org/abs/2601.16621)
- What to Admit and How to Present 已区分准入与呈现，并把属性转成确定性准入及类型化通道，其呈现对照向同一生成器分栏展示已准入的内容。它是直接近邻，应在我们方法里比较同一批来源的分栏呈现与实际操作限制。MRPrompt 的研究也已区分选材、作用边界与落实。QAMC 的可检验增量是对同一交付物中多种作用进行有范围的执行，并在相同来源下改变真实决定。单独使用标签、模块组合或提示不足以说明新增贡献。[What to Admit and How to Present](https://arxiv.org/abs/2610.11188) · [MRPrompt](https://aclanthology.org/2026.findings-acl.1175/)
- 三套测评分别观察原偏好、场景表达及用史风险与效用。其数据分布和评分差异直接报告。[RPEval](https://arxiv.org/abs/2601.16621) · [BenchPreS](https://aclanthology.org/2026.emnlp-main.1040/) · [PersistBench](https://arxiv.org/abs/2602.01146)
