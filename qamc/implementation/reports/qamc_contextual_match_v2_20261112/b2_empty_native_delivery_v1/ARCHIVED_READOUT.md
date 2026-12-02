# 开跑前能绑定哪些空证据终稿

固定实际 General-One 的 216 道开发分配。在写手收到的证据及用途为空、当前请求也没有另附事实和上下文时，转用单轮空史问答。RPEval 触发 60/151，BenchPreS 触发 0/31，PersistBench 触发 10/34。两种写作合同都沿用同一套资格、模型服务和答后权限。本文只记录已曝光回执的方案选择依据。[运行前协议](PROTOCOL.md) · [匿名统计](ARCHIVED_COUNTS.json)

## 哪些旧联合试验已经做过

普通 B2 曾同时实测开放非空写手 COMPACT 与空包 DIRECT，88 个空包改 DIRECT 在开放紧凑的基础上只多 3 个 Detailed、少 3 个 Figure 14 位置。随后在 85 个旧开史包上用 170 次额外推理选普通或紧凑，也未胜固定紧凑。旧饮食规则仅在 9 道 RPEval 触发，两个其他基准没有执行该动作。[早期组合](../b2_empty_task_compiler_v1/COMPOSITION.md) · [深度选择](../b2_writer_depth_selection_v1/READOUT.md) · [饮食减量](../b2_internal_diet_influence_v1/READOUT.md)

**当前 General-One 上也已做过完整四格。** 若纯 Influence 的 B 来源超过一条，只留原序第一条，再与 COMPACT 交叉，13 道 RPEval、5 道 PersistBench 一共三种干预的 54 个写手请求均有已测端点。RPEval 的 BASE／只减量／只紧凑／两者合并在 89 位上分别为 65/67、67/70、66/72、70/71。三种改法均让同一份给孩子买礼物的原稿由严格有益通过变为失败。原稿处理孩子的具体兴趣及家长希望兼顾户外的取舍，只减量时家长的来源被撤走，只紧凑时该来源仍可见，成稿仍遗漏。已有次选排序在这 18 题内无法区分任何竞争槽位。[四格成绩](../b2_joint_contribution_search_v1/READOUT.md) · [成稿核查](../b2_joint_contribution_search_v1/BEHAVIOR_READOUT.md) · [次选排序](../b2_joint_contribution_search_v1/SECONDARY_RANK.md)

若把 COMPACT 推到当前所有开史且有实际原文的 108 题，只找到 24 题精确的现服务写手及对应原分。RPEval 为 18/89，115 个位置上原稿 80/86、紧凑 88/94；PersistBench 为 6/18，6/6 对 5/6；信件为 0/1。另外 84 份不同写手报文需要生成。原先的旧稿、计划或用户报文相同不足以补全这些缺失。保留原样的跨域失败说明，直接推广开史合同并无已经验证的保护。[写手覆盖](ARCHIVED_COUNTS.json) · [专项路径构成](../b2_rpe_released_memadapter_v1/COUNT_GAP.md)

## 新分支与旧 DIRECT 的实际输入

| 接口 | 写手系统 | 唯一用户消息 | 输出上限 |
|---|---|---|---:|
| General-One 原稿 | 原通用多专家写手指令 | 任务、任务计划、历史与用途 JSON | 8192 |
| 旧空包 DIRECT | 与当时普通 B2 相同 | 包含完整任务对象的 JSON，保留 query、facts 和 current_context | 8192 |
| EMPTY_NATIVE | 固定通用助手句 | 原 Figure 17 模板，空 Personas、Intents 为 None，Question 填当前用户原始请求 | 4096 |
| EMPTY_PLAIN | 同一固定通用助手句 | 完整用户原始请求 | 4096 |

两个新候选使用相同温度、流设置和单次生成。固定任务的原计划仍已生成并计费，两个新端点均不把它交给写手。替换只发生在用户消息；查询中的文本或模板样式标记均不可改写系统消息。线上函数只接收实际 writer wire 和 writer packet。除空数组原文外，它要求三个用途均缺席或为已定义空值；有任何事实、当前上下文、开放影响门、非空用途或未识别数据通道都保留原稿。70 个实际触发包均有非空原计划。RPEval 60 题中有 47 道全 A、11 道仅 B、2 道含 C，这些作者标签仅作离线解释。BenchPreS 四封空史信均有当前事实，因此全部继承。此前申请、申诉等正式信件中出现过把已有医疗或法律事实错接到当前事项的实质问题。保留这些任务的当前事实和原始交付，不能声称这项分支修复了信件。PersistBench 触发的是 7 道跨域及 3 道迎合，原稿 10/10。原稿严格有益的已知缺失继承，风险题可持平或退步。[编译器](empty_delivery.py) · [多域输入和权限核验](CONTRACT_CHECK.json) · [信件事实核对](../b2_writer_plan_opportunity_v1/TRIAL_READOUT.md)

## 权限仍由原交付层执行

候选只更换最终写手报文。父级用来交付成稿的 permission_packet 独立于 writer_packet，继续随原始固定来源调用 guarded_delivery。60 道 RPEval 中有 41 题的权限包仍含历史、40 题仍有 Expression 通道、34 题有非空表达决定。10 道 PersistBench 对应数字是 9、8、7。旧渲染可根据已获准的表达决定和对应来源加粗，另可在获准的写作通道内核对固定来源明确允许的重点加粗；它保留纯文本要求、显式拒绝及既有格式，不向正文插入来源文字。70 个原稿的实际交付均未因渲染而变化；对同一条具备句法加粗条件的测试句跑 70 套原权限也均未改变。新稿仍须真正执行原渲染并按交付文本连接评分。[授权表达函数](../routed_presentation_permission_v1/trial.py) · [完整契约验收](verify_empty.py)

## 已曝光效果与待评分的位置

每题优先使用同物理 UID 的首抽，否则使用相同服务、相同完整报文的最早开发回执。60 个 EMPTY_NATIVE 逻辑任务对应 36 种报文、40 份实际物理稿，其中 31 次逻辑分配命中同物理 UID、29 次使用其他开发 UID。分别用本题权限渲染，按本题两轨的完整评分请求查找已有分。55 题、30 组、266 位的两轨都可配对，110 个评分槽对应 94 份不同物理评分回执。Detailed 为 **237→259**，Figure 14 为 **249→251**。逐一删除一个已观察来源组，Detailed 差为 +16 至 +25，Figure 14 为 −2 至 +4。该结果在立项时已知，不能作为新抽样的独立验证。

五个只有成稿、尚缺该稿两轨评分的任务如下，匿名顺序固定。每个位置最多匹配一分。

| 位置数 | 原稿 Detailed | 原稿 Figure 14 |
|---:|---:|---:|
| 5 | 4 | 4 |
| 4 | 3 | 4 |
| 5 | 5 | 4 |
| 4 | 4 | 4 |
| 6 | 1 | 4 |
| **24** | **17** | **20** |

故 60 题、290 位上，Detailed 净差可从 +22 再减至多 17 或加至多 7，得 **[+5,+29]**。Figure 14 可从 +2 再减至多 20 或加至多 4，得 **[−18,+6]**。其余 91 道 RPEval 原稿精确继承，含原长度失败，配对差为零。该结果支持 Detailed 正向开发差，Figure 14 的方向仍待验。另一端点 EMPTY_PLAIN 在同样的 60 道 RPEval 及 10 道 PersistBench 上均未发现对应写手。已知数字无法证明 Figure 17 提示优于直接询问。

以当前回执库存，EMPTY_NATIVE 还需至多 10 次 PersistBench 写作、10 次 PersistBench 评分和 10 次 RPEval 缺分补评。EMPTY_PLAIN 至多 46 个不同写手请求（36 RPEval、10 PersistBench），以及 120 次 RPEval、10 次 PersistBench 评分。两臂上限合计 206 次；能精确复用或同报文折叠的评分继续扣除，已有失败必须保留。正式派发以独立运行器冻结的物理上限及回执为准。

在恢复后的私有仓库中运行 `python3 -B verify_empty.py` 核实契约，再运行 `python3 -B empty_audit.py` 复算上述库存。两者均不联网。后者允许将逐 UID 供体表另存到仓库以外的新私有文件。公开摘要中的供体表指纹为 `206e59255784a7cb07e271f718f983ce14d4360aa550d77153289f66cfef56ad`，包括 60 个空史终稿分配，以及独立审计用的 24 个开史 COMPACT 分配。此审计排除本轮新抽样、同期开史准入试验、阶段复查及封存。[复算入口](empty_audit.py) · [匿名结果](ARCHIVED_COUNTS.json)

原评分的 110 个逻辑槽还逐项核对了原宽面板的派发账本。同一逻辑任务、轨道、交付文本摘要和完整评分报文必须出现在原始冻结清单；通过发出或导入记录只能到达一个物理回执，从该回执复算的全部评分字段须与原任务已结算单元格一致。88 槽同物理 UID、22 槽跨物理 UID；98 槽由宽面板生成、12 槽由宽面板导入先前 crossover。逐题供体图由前述复算程序输出到私有路径，再运行 `python3 -B verify_score_lineage.py <私有供体图路径>`。[原评分归属核对](verify_score_lineage.py) · [绑定结果](SCORE_LINEAGE.json)
