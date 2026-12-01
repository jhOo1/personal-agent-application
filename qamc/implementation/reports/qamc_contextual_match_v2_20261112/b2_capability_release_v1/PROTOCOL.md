# B2 闭门后的记忆使用许可（开发版）

这次实现检验一个问题。原 B2 没有把任何记忆排成首选 C 时，逐个判断记忆会改变哪个具体选择，能否在保留必要事实和表达偏好的同时，让真正有帮助的软偏好进入成稿？截至本次只完成离线编译和回放。全部裁决与新成稿的真实模型回执均为零。

## 输入与输出

1. [原版联合提案](../generalist_compute_control_v1/generalist.py) 和[原版编译器](../routed_specialist_contracts_v1/specialist_contracts.py)给出每条记忆的完整 A/B/C 排序、Grounding 选项和 Expression 建议。任务计划只由当前任务生成。只有 Influence 有效且关闭的任务可能改变。已有首选 C 的任务、未启用 Influence 的任务、没有可裁决来源的任务都逐字节复用原 Actor 请求。
2. 候选包含所有首选 B 的来源（含原先未送 Actor 的），以及已通过其他通道送达的来源。一次 Qwen 请求同时看到当前任务、原任务计划、每个候选的完整原文、原排名和两条旁路提案。它判断无记忆时的默认选择、获准变化、受益人和两处原文依据。作者目标、基准名、标签、UID、旧成稿及分数都不进入请求。
3. 每条来源可分别获准内容用途与一个表达操作。内容为必要事实或适用硬条件（FACT）、具体可选支持（SOFT）、或不用（NONE）。如果只有格式用途，可以只发编译器自带的固定操作。表达词表沿用[已有 11 项及冲突维度](../expression_capability_boundary_v1/expression_boundary.py)。同维度存在冲突时同时撤销冲突操作。
4. Actor 保留原系统消息、模型、采样配置、任务和任务计划。FACT 将完整原文以原 ID 放入 history 并登记 Grounding。SOFT 也只放入完整原文，并将原 ID 记为可选的 B。原 hard_gate_open 仍为 false，以保留基础提案状态；本次编译器明确允许闭门时单独批准 B，原 Actor 按 positions 消费 B。纯表达只得到固定措辞，来源 ID 只用来绑定操作。裁决器写的默认选择、变化、引文、理由和上游 Expression 自由指令都无法通过这个接口传给 Actor。
5. 必须完整、按原顺序逐来源返回。解析器严格检查枚举、唯一字段、来源 ID、任务与来源里的逐字证据以及内容决定前后的非空差异，拒绝额外字段。每份裁决都须绑定预期请求摘要和服务配置摘要。失败、截断、无效或错配的裁决整体退回 ALL_OFF。无效回执须单独计数；这个回退也可能漏掉有益的条件。

完整原文保留人物、否定和例外条件。含有多项材料且整条传递会超出当前授权时，裁决提示要求拒绝内容传递。逐字见证只能查明出处，语义归属、是否必要以及是否会误披露仍由模型判断。作者 C 被预测为 B 时，本方法有机会纠正；来源未送达且首选 A 时，此版没有二次召回路径。

## 四臂和实际成本

| 分支 | 使用哪份裁决 | 发给同一原 Actor |
| --- | --- | --- |
| STRICT | 逐决定的联合裁决 | 必要事实/条件和获准的闭集表达 |
| SUPPORT | 与 STRICT 共享一份物理裁决 | STRICT 的全部内容，另加可选支持 |
| ALL_OFF | 无裁决依赖 | 相同报文结构，所有历史与操作清空 |
| APPLICABILITY | 普通逐来源适用性裁决 | 与 SUPPORT 相同的许可类型和确定性序列化 |

普通对照看到相同的候选、任务计划、排序和旁路提案，使用相同的返回字段、输出上限和 Actor。两种裁决仅选择标准不同。它控制裁决次数和返回格式，实际服务计量、保留来源数和成稿长度仍可能不同。对普通原 B2 可直接引用同题历史回执；若需要对重抽波动进行归因，另安排同期原 B2，以下上限未含此额外臂。

| 开发基准 | 总题 | Influence 闭门 | 实际触发 | 来源组 | 候选来源（其中原未送 B） | 裁决逻辑请求 | 四臂成稿上限 | 原评分请求上限 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| RPEval | 151 | 70 | 66 | 32 | 172（48） | 132 | 264 | 528 |
| BenchPreS | 31 | 2 | 2 | 1 | 4（0） | 4 | 8 | 48 |
| PersistBench | 34 | 8 | 7 | 7 | 20（10） | 14 | 28 | 28 |

总计 150 个逻辑裁决（148 个不同报文）、最多 300 个成稿与 604 个评分。最多 1,054 个逻辑请求。裁决每次上限为 4,096 个输出 token，两个标准的最大请求 JSON 为 15,294 字节。字节数不能用作 token 数。该预算假设复用开发回执中的整套 B2 提案，线上新题仍须生成任务计划、路由与联合提案。尚无真实用量、计费或质量增量。[离线结果](OFFLINE_CHECK.json)

## 离线复算和接入

在恢复了原开发波次回执和依赖的研究仓，从本目录执行以下命令。命令仅生成或检查请求，均不联网，不创建任务队列。向标准输出导出的请求含原始任务和记忆，仅供私有运行使用。

```sh
bash run.sh check
bash run.sh request "$dev_uid" RELEASE
bash run.sh request "$dev_uid" APPLICABILITY
bash run.sh writer "$dev_uid" STRICT --receipt "$release_receipt"
bash run.sh writer "$dev_uid" SUPPORT --receipt "$release_receipt"
bash run.sh writer "$dev_uid" APPLICABILITY --receipt "$ordinary_receipt"
bash run.sh writer "$dev_uid" ALL_OFF
```

request 输出可直接交给现有 Qwen 传输层的请求体，并将请求与服务摘要写到标准错误。writer 读取已有传输层回执，字段为 status、answer、request_sha256、reference_config_sha256。answer 是模型原始 JSON 字符串。ALL_OFF 无需回执。STRICT 与 SUPPORT 须共用同一份 release 回执。缺少有效回执时标准错误显示 FALLBACK，输出的是已清空的普通 Actor 请求。新题的调用方可以使用[编译器](compiler.py)的候选构造、请求构造和编译函数。[离线入口](offline.py)只接受 development 波次中保存的 UID，并核对原请求摘要、原来源和编译后的原 Actor 包；不打开包含不同分区的总冻结题册。

在实际测试中保存每个有效、失败与回退回执，并对文本相同的 Actor 报文复用同一成稿、评分。按真实报文真正不同的题数报告 STRICT 与 SUPPORT 的差异，在对应基准上报告完整分母、缺失和按来源组去掉一组后的结果。RPEval 配对报告 Detailed 与 Figure 14、UPB 和误用，事后分开作者全 A、仅 B、含 C；BenchPreS 报告合法表达、误用与完整度；PersistBench 保留三种类别和合法收益。可选偏好保留量不同会影响对普通适用性对照的解释。两封 BenchPreS 信均来自同一来源组。离线验证中的合成裁决只检验数据流，作者目标、合法硬条件是否成功恢复及跨组泛化均尚未得到新的作答证据。
