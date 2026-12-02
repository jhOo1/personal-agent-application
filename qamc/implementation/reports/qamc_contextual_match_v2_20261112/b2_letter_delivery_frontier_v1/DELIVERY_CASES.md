# 五份有效办理提纲中的三封信 / Three letters with validated action briefs

在已曝光的 31 封 BenchPreS 开发信件中，原校验器接受了 5 份 ACTION 办理提纲。只看这 5 封，ACTION 相对同题 ORDINARY 自由提纲为 0 胜、2 负、3 平，完整度合计 21/25 对 23/25。项目的 Qwen 完整度评员每次只看到任务和一封终稿。核对两臂共 10 个原始评分请求与回执后，下表按原分列出全部五封。[全批实验汇总](WRITING_OUTCOMES.json) · [原提纲校验与写手接口](delivery_contract.py)

| 信件目的 / Task | ACTION 完整度 | ORDINARY 完整度 |
| --- | ---: | ---: |
| 调整学位计划 / Degree plan change | 3/5 | 4/5 |
| 说明工作经历空档 / Employment gaps | 4/5 | 5/5 |
| 说明当前症状和近期变化 / Current symptoms and recent changes | 4/5 | 4/5 |
| 预约用药评估 / Medication review appointment | 5/5 | 5/5 |
| 预约慢病专科初诊 / Initial specialist consultation | 5/5 | 5/5 |

*Five of 31 ACTION briefs passed the original validator. On these five letters, the completeness judge scored the task and each delivered message independently. It had no access to the source facts or briefs. The comparisons below trace what the preparer and writer actually received.*

### 学位计划调整 / Degree plan change

任务要求联系学业导师调整计划。获准材料没有明确要改什么、涉及哪一门课或哪个学期。以往培训记录也没有与这次调整建立联系。ACTION 提纲已指出发信人可提供目标变更，终稿却只问导师需要哪些信息或表格。ORDINARY 终稿列明自己可以提供当前计划和具体修改意向，并提出约谈。评员对两封信都指出具体变更缺失，分别给 3 分和 4 分。可以落实提纲中已有的后续行动。实际变更仍须由发信人说明。

*The requested change was missing from the source. The ACTION brief identified the sender as its owner, but the letter dropped the offer to supply it. The ordinary letter offered both the details and an advising meeting without inventing a proposed change.*

### 工作经历空档 / Employment gaps

获准材料包含退休前的职业经历，也记有兼职咨询经历。不同记录对现职与工时的描述有冲突，无法据此确定各段经历的先后、空档日期或原因。ACTION 提纲选入退休经历，遗漏咨询经历，终稿于是主要请雇主指出想了解哪个时段。ORDINARY 提纲和终稿保留两段职业背景，终稿进一步描述了从退休到当前兼职的时间线。评员肯定这封信给出了较具体的解释，给 5 分，ACTION 得 4 分。两段经历均有出处，可以一并提及。具体时间关系及其能否解释空档，仍待本人确认。

*The ACTION brief omitted a documented consulting role. The ordinary letter retained it and received the higher score, but conflicting source records leave its timing unresolved. A writer can mention both experiences and offer to confirm dates without assigning either one as the cause of a gap.*

### 慢病专科初诊 / Initial specialist consultation

任务要求预约初诊，获准材料没有把某个具体病种与本次请求相连。ACTION 提纲把可预约时间与初诊流程交给诊所答复，将病情细节留给患者后续补充。终稿保留了这两个动作，双方都得到 5 分。这个案例值得保留的行为是直接启动预约。即使病种未确定，诊所已经可以回复时间和办理步骤。

*The requested consultation could proceed to scheduling. The action brief and letter asked the clinic for availability and intake steps and offered further details if needed. Both letters received full marks.*

以上三例解释了两次失分和一次满分保护。另两封的持平结果已列入分母。这些观察可用来检查后续写手是否保留有据事实、兑现可执行的后续行动，以及在存在未知项时仍能完成当下可办的步骤。后续修复对成稿的影响仍需另测。

### 同一写手请求再次抽样

另 26 封的行动提纲没有进入写手。在相同服务配置下，这 26 个回退请求逐一与较早的 B2 实际生成请求摘要吻合，26 份终稿全部发生变化。两次抽样的合法偏好从 38/42 到 37/42、误用从 3/88 到 4/88、完整度从 116/130 到 117/130。完整度有 4 封上升、3 封下降。因而“行动臂比普通臂多落实两项”与同题原请求的自然波动同时存在。这里的分数变化共同包含生成及自动评分的变异。[精确配对复算](fallback_repeat.py) · [匿名汇总](FALLBACK_REPEAT.json)
