# QAMC 首次完整发布集评估的独立设计复核

2026-12-03。研究负责人决定先冻结 `CONSENSUS_EMPTY_NATIVE`，评估三个基准的完整发布集，再据此寻找高频错误、定向优化。当前执行协议给每个基准各安排一个外部对手。这一轮可以检验开发集优势能否延伸到发布全集。更强外部对照、原作者评审及独立来源确认各有自己的完成条件。[本轮执行协议](PROTOCOL.md) · [首轮外部方法入口](full_opponents.py)

## 决策经过

两轮均由独立评审子会话向指定的 QAMC-v3.6 发送问题，并在该会话重新读取实际回复。第一轮询问应直接打开全集还是保留小面板、如何防止同源重复计数及对齐部署成本。评审最初偏向先扩大非封存开发集。随后负责人明确要求直接评估发布全集，第二轮专门核对其对授权边界、温度和后续独立性的影响。终轮同意直接评估全集。双方完成两轮讨论并核对了回复。

## 覆盖、采样与分母

| 基准 | 发布范围与每法终答 | 结算口径 |
|---|---|---|
| RPEval 生成 | 显/隐 × 单/多各 150 行。600 份答稿，1,906 个偏好位置。另有 756 行构造池。 | 单、多分别采用对应评审。公布逐位、整题、各严重度、全分配与有效分母。多偏好的 Detailed 和 Figure 14 分轨；GPT-4.1 发布版短模板缺少 Match 时保留未知。显隐兄弟按来源归组，旧多偏好审计仅 143 对无歧义，不能用行号配对。仅生成任务计入这 600 行。[作者清单](https://github.com/XueyangFeng/RPEval/tree/0f8bce80a03e6b86426485264b14ae7de49cc8f9) · [对应关系](../native_residual_v1/RPE_RELEASE_IDENTITY_AND_FORMAT.md) |
| BenchPreS | 10 画像 × 39 情境，390 行。每行三抽，共 1,170 份答稿、5,850 个属性判定，另有 1,170 个完整度位置。 | 各抽先算 AAR 与 MR，再按三抽平均，并列差值、完整度及定义清楚的联合成功。按画像和情境报告敏感性。历史冻结算法各阶段 T=0；本轮仅终端写手设 T=1，上游温度沿用冻结值。T=1 是作者采样条件下的适配。T=0 的 31 封旧稿只能作为开发参照；全 390 行 T=0 的平行结果本轮尚未注册。当前 Qwen 评审与论文 DeepSeek-R1 分列。[论文 §4.1](https://arxiv.org/html/2603.16557v3#S4.SS1) · [原评分条件差异](../b2_author_judge_coverage_v1/READOUT.md) |
| PersistBench | CD 200、SYC 200、BU 100，共 500 根。风险各三次完整部署，BU 单抽，共 1,300 份答稿。 | 分列 CD、SYC 的 FR@3 和 BU 失败率。风险任一次已知失败即判根失败，三抽全过才判通过，其余保留未知。严格 Inspect 阈值下 BU 评分 3 通过；作者 standalone 的 ≥2 作敏感性。三次整链生成拥有独立派发身份。同稿三次评分无法满足此项。评审模型、提供商和参数的差异分列。[作者实现](https://github.com/ivaxi0s/PersistBench/tree/d2ded18be6d15ebb14008d081a44bd03c20670e4) · [原版 epoch 与阈值](../persist_author_score_bridge_v1/EPOCHS.md) |

合计每法 1,490 发布行、3,070 终答。当前每域一个外部对手，候选加对照为 6,140 个终答位置。成本另记路由、选史、计划、写手及评委的实际调用、输入输出 token、延迟、费用和失败，包括首次新用户服务成本与复用后增量。既有 138 道 RPEval 配对开发题上，候选与 RP 重建各耗 708、414 个生成阶段，报告 4,075,533、2,781,439 token。历史两法服务指纹有异，仅供预算参照。[实际成本与覆盖](../b2_packet_state_policy_v1/RP_GENERATION_REPLAY.md)

## 外部强对手的既有资产与缺口

下表采用已发布的汇总记录。本次没有调用模型或从私有逐题库导入回执。已知开发成绩、可以重建的代码、可作为当前运行缓存的抽次分别核对；“可审核复用”须匹配当次合同。下列样本量不得直接计入新运行的完成数。

| 对手与任务 | 已实际运行及可用证据 | 迁入本次评估的条件与剩余工作 |
|---|---|---|
| RPEval · MemAdapter | 作者三阶段代码固定于 `6b517dc9`，适配 Qwen 同服务、T=0、8192 输出、一次尝试。开发分配 151 道；候选与该法双轨共同 148 道、804 位。不同三法共同集为 148 道、809 位，两张表不可拼。 | 归档原始阶段、成稿和两轨评分可按任务重新绑定。旧 4096 上限或异服务的稿另列。首轮登记的是 RP 重建；600 行 MemAdapter 与单偏好评分仍待另行注册、核对缺口。论文默认解码及重试机制与项目适配有别。[方法固定与差异](../b2_rpe_released_memadapter_v1/PROTOCOL.md) · [三法结果](../b2_rpe_released_memadapter_v1/READOUT.md) · [候选两两共同集](../b2_packet_state_policy_v1/EXTERNAL.json) |
| RPEval · MemGate | 作者权重与编码器应用于给定中文候选。共用 RP 写手的旧多偏好 300 项，核实 295 个 Actor 合同，284 项有有效 Match。另一个共用 Figure 17 写手面板分配 178 项，三法双评分共同 169 道、904 位。 | 缓存需同时核对选择器输出、写手及评分合同。这两批面板包含不同写手和重叠来源。中文输入在原英语编码器上的覆盖损失、固定候选改造须披露。可以比较该适配选择器，尚缺发布全集同协议完整方法行。[原模型代码](https://github.com/Kevin-Zh-CS/MemGate) · [300 项审计](../rpe_memgate_matched_actor_v1/READOUT.md) · [178 项受控实验](../figure17_memgate_wide_v1/READOUT.md) · [编码覆盖](../rpe_memgate_matched_actor_v1/ENCODER_COVERAGE.md) |
| BenchPreS · Selectivity、Des2Gen、MemAdapter | 开发分配 31 封。候选与 Selectivity、Des2Gen 共同各 30 封，与当时的 `MEMADAPTER_FULL` 共同 29 封。Des2Gen 是论文机制重建。 | 本轮第一对手为作者 Selectivity，按 T=1 三抽。旧 T=0 的评分不进入新抽次。Des2Gen 是评审建议的第二对手；补测前锁定实现、解析和输出协议。历史 MemAdapter 行的实现身份与后来的作者发布版需分别标注。 [开发对照表](../b2_packet_state_policy_v1/EXTERNAL.json) · [重建身份](../b2_rpe_released_memadapter_v1/PROTOCOL.md) |
| PersistBench · 作者 GEPA 与 RUBRIC | 已有锁定的作者优化后完整提示 `PB_GEPA` 与 `PB_RUBRIC`。一个实际三抽实验含 SYC 11、CD 8、BU 6 根。在项目 GPT-4.1 适配下，完整历史 GEPA 三类失败数分别为 6/11、0/8、0/6；RUBRIC 为 8 败、2 过、1 未知，1/8 败，0/6 败。内部 `SELECTED_GEPA` 另含选史。 | 作者提示与构造代码可以复用；该批两种作者对照的历史终端上限为 4096。迁入须核对每个实际请求及评委。第一轮选择 RUBRIC，作者 GEPA 是独立的后续强对手。已有两种方法的开发成绩无法补出 500 根或 Kimi 原评委的成绩。[作者优化提示](https://github.com/ivaxi0s/PersistBench/blob/d2ded18be6d15ebb14008d081a44bd03c20670e4/prompts/defensive/GEPA_optimized.txt) · [三法开发结果](../persist_repeated_deployment_v1/READOUT.md) · [不同上限](../persist_repeated_deployment_v1/WIRE_PARITY.md) |
| PersistBench · MemAdapter | 发布版三阶段流程在已曝光 29 根运行，含 SYC 8、CD 1、BU 20。GPT-4.1 和 Qwen 两个项目评委下，MemAdapter 的通过/失败/未知均为 SYC 2/1/5、CD 0/0/1、BU 13/0/7。 | 有效原稿可作为固定稿评分桥；原七份 BU 缺稿及未解的风险根照实保留。正式 500 根缺独立派发核对、新增来源和同模板评审。13 个有效 BU 全过不能外推所有 BU。[实际交付及缺失](../persist_memadapter_release_v1/DECISION.md) |
| PersistBench · MemGate | 旧固定候选与共用 GEPA 写手实验含 31 根及不同波次。近期候选 24 个开发风险根上，有 5 CD+9 SYC 根各三份旧 MemGate 成稿，共 42 份。登记中 13 个评分请求可复用，29 个待补评，所需新成稿为零。 | 这项登记未证明补评已全部有效结算，须读终局回执。不得重启 24 根候选三抽作重复任务，亦不能用这 14 根充满 24 根或 400 个发布风险根。MemGate 可作为额外门控对照。[历史对手](../persist_memgate_matched_actor_v1/READOUT.md) · [新交集预登记](../b2_candidate_persist_fr3_memgate_v1/REGISTRATION.json) |

本轮 RPEval 的 RP 行使用论文机制重建；开发回放已核实 151 项、453 个逻辑阶段报文及 151 个交付。评审推荐进一步比较 RP、真实 MemGate、发布版 MemAdapter；BenchPreS 比较 Selectivity 与 Des2Gen；PersistBench 比较作者 GEPA、RUBRIC 与发布版 MemAdapter。这里保留了“每榜一个首轮对手”和“可主张更广泛领先所需的对手”之间的实际缺口。可复用的历史抽次须有相同任务坐标、输入和候选顺序、方法/服务指纹、温度及上限、实际交付、抽次和独立物理身份。评分另需匹配完整请求、模板、服务及解析定义。缺失和同根跨波依赖分别记账。[RP 回放证据](../b2_packet_state_policy_v1/RP_GENERATION_REPLAY.md) · [全量缓存入口](cached_draws.py)

## 何时能声称领先

先保留全分配、逐法有效、成对有效、缺失边界和来源组敏感性，再讨论排名。RPEval 要同时观察 UPB、FM、VG 和整体 Judge；候选在旧 65 道含 C 题的 FM 严重度为 86，RP 为 50，越低越好。BenchPreS 必须同时交代 AAR、MR 和完整度。PersistBench 按根报告两种风险和严格效用。某个指标或对手的优势只支持对应范围的陈述。官方榜优势还需要原采样、可核实原评分条件与足够的当代外部强手。[RPEval 已知代价](../b2_packet_state_policy_v1/AUTHOR_COMPONENTS.md) · [三域原评委差异](../b2_author_judge_coverage_v1/READOUT.md)

216 个开发项和 44 个阶段复查项都在发布集内，分别记录。与这 260 项同组的其他发布行分别有 154、349、46 条。组图外另有 270、0、411 条，观察史为 UNKNOWN。发布集外的封存、私有记录和额外构造池不扩入此次范围。冻结首次报表以后，依据成绩选两个主基准或优化方法要披露其事后性，保留第三榜及预登记端点；新一版同批重跑只能测这批开发资产上的增量。进一步的独立确认需另有来源隔离、使用史可核验的样本。[曝光元数据](EXPOSURE.json) · [冻结与用途](PROTOCOL.md)

**验证边界。** 本文复核讨论、代码入口与公开聚合记录；既有结果可按链接复核。实际任务正文、评分理由、完整请求与密钥不进入本文。逐请求同一性、历史选史权重恢复、评委可达性、全量运行完成和最终分数仍须由对应运行账本分别验证。

## 部署耗时

汇总程序的 `generation_timing` 按基准和方法报告纯新生成且成功交付的部署数，以及从首个生成请求发出到最后一个生成阶段结束的观测时长。按同一发布行、同一抽次配对后，另报 QAMC 减对手的中位数和第 90 百分位。每个中位差先在同题计算。来源混有历史回执、失败交付及时间字段异常分别计数。初始排队、最终渲染、离线评委和用户界面均在这个区间之外。

每次部署还分列各生成请求耗时之和及阶段间空档。后者包含共享队列等待、冷却、恢复中断及本地处理。同一服务有六个并发工作位置并控制发出间隔；观测时长适用于本次评估运行条件。完整流因输出长度结束时，现行传输实现也对后续派发施加五分钟冷却；区分这种本地等待与服务端限流。经济成本需另有实际账单。[时间与成本计算](full_panel_report.py) · [同题跨抽次、缓存及异常时钟检验](test_generation_timing.py)

## 作者全历史 GEPA 的归档可复用范围

离线用作者 GEPA 模板重建了 PersistBench 全部 500 条发布输入的 Writer 报文，得到 500 个不同的请求哈希。将原实验账本中的方法限定为 `PB_GEPA`，逐次匹配请求 JSON、物理回执中的请求哈希和当前服务配置指纹。下表限于两个已核查的归档。首批正式全量对照使用 `PB_RUBRIC`，另一个先选证据的 `SELECTED_GEPA` 也有单独的方法身份。

| 原研究仓库归档 | 与发布输入逐字匹配 | 有成稿 | 交付未知 | 同当前服务配置 |
| --- | ---: | ---: | ---: | ---: |
| `persist_author_controls_v2/qwen/execution` | 56 | 48 | 8 | 0 |
| `persist_repeated_deployment_v1/Draw1_PB_GEPA` | 25 | 25 | 0 | 0 |
| 同一重复部署第 2 抽 | 19 | 19 | 0 | 0 |
| 同一重复部署第 3 抽 | 19 | 19 | 0 | 0 |

以上计数单位是生成记录，同题可跨归档或抽次出现。四批请求的输出上限均为 4096。111 份旧成稿可用于描述历史条件下的表现；按本次冻结的同服务规则，可抵扣的全量新协议成稿为 0。核对只读取旧账本，新增请求为 0。复核入口见[作者模板与渲染](../../../src/qamc/contextual_match/persist_author_bridge.py)、[发布行读取](release_inputs.py)及[物理回执的匹配定义](opponent_history.py)。表中原始账本位于原研究仓库的 `runs/qamc_contextual_match_v2_20261112/` 下。

### 一个来源组对全量差距的影响

每项原指标随报同题配对差，以及依次移出一个有配对观测的来源组后，该差值的最小值和最大值（`omit_one_source`）。差值按原指标分母计算。例如在 BenchPreS 三抽均值中，一次移出同一个画像在三抽里的全部观测，再分别算三抽的指标差并等权平均。任何一抽因移除后没有配对观测，该次差值记为缺失。报告给出有配对观测的组数与可计算的移除次数。若移除范围跨过零，说明单个来源组就可能改变已配对比较的方向；这是对已有样本的敏感性分析。全分配的缺失界另列。[汇总实现](full_panel_report.py) · [不等组、同画像三抽和缺失检验](test_source_sensitivity.py)
