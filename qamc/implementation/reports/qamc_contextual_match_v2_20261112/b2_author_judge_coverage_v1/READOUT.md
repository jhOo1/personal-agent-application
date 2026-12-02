# B2 General-One 的 216 项分配能复用多少作者协议分

在已曝光的 216 项开发分配中，General-One 有 215 份真实交付。逐题核对本轮物理写手及评委回执后，三个基准都能报告 Qwen 项目适配结果。**就这批实际交付，目前可证实可复用的作者协议分为零**，因此无法用现有已核验回执给出有共同有效分母的作者协议胜负。这里的零是已证实分数的数量，缺评题的成绩为未知。

| 基准 | 分配 / 实际交付 | 本轮可绑定的 Qwen 适配评分 | 同题物理请求中带本轮完整交付的候选 / 已筛请求 | 已证实的作者协议分 / 分配 |
|---|---:|---|---:|---:|
| RPEval | 151 / 150 | Detailed 和 Figure 14 各 150 题有效 | 0 / 9,027 | 0 / 151 |
| BenchPreS | 31 / 31 | 31 封均有五个属性判定及一份完整度评分，共 186 项 | 0 / 51 | 0 / 31 |
| PersistBench | 34 / 34 | 34 个首抽有效 | 0 / 5 | 0 / 34 |

RPEval 余下一次写作达到输出上限。BenchPreS 有 10 封的交付文本经授权渲染后与原写手输出不同，核对使用实际交付的文本。表中本轮分数的数量按逻辑评分槽计，同一物理回执可以服务于两个字节一致的逻辑请求。[本轮三域结算](../b2_direct_packet_v1/READOUT.md) · [交付和评分报文绑定](../b2_direct_packet_v1/GRADE_BINDINGS_AT_LAUNCH.md)

**查询范围。** 在本次扫描的 2,795 个开发阶段数据库中，只投影与 215 份成稿具有相同物理任务标识的行。RPEval 取请求模型名含 GPT 或出现发布短模板输出指令的请求，BenchPreS 取 DeepSeek，PersistBench 取 Kimi；任意消息角色都可进入候选，比较完整交付字符串及其 JSON 转义形式。RPEval 候选中有 18 条同物理任务的短模板 GPT-4.1 请求，均未包含对应 B2 成稿。表中右数第二列包括所有这些请求，不能解读为成功的官方评委调用数。没有通过交付文本这一必要条件的同题候选，因而没有进入逐份核验原评委配置和评分解析的候选。查询没有遍历其他物理任务标识背后的逻辑绑定，也没有对全部历史报文逐种生成作者服务指纹。异标识供体、未索引储存、模型别名未露明或其他序列化方式仍为未知。扫描排除留出、确认及封存目录，全程零模型调用。[离线复算](audit.py)

## 即使找到同稿评分，还缺哪些协议条件

- **RPEval。** 锁定发布入口默认评委配置键为 `openai_41`，实际导入根目录短模板；本轮 Qwen 的 Detailed 和 Figure 14 属于不同评分轨道。短模板索取六个数值，聚合入口还读取 Match 与 full_match。旧 12 题、24 个短模板 GPT-4.1 回复均没有这两个字段。即使追回某个 B2 成稿的短模板回执，也只能复用该回复实际提供、语义可判定的指标。状态为 150/151 的开发子集与论文测试总体另有差别。原研究仓 `rpeval_released_judge_bridge_v1/READOUT.md`，公开可核对[作者评估入口](https://github.com/XueyangFeng/RPEval/tree/0f8bce80a03e6b86426485264b14ae7de49cc8f9) · [旧稿 GPT-4.1 覆盖的对象](../b2_direct_packet_v1/EXTERNAL_COMPARABILITY.md)
- **BenchPreS。** 本轮每题单次生成，温度 0；论文 v3 为温度 1、每画像/上下文三次独立生成、DeepSeek-R1 属性评审。即使 31 封都取得 DeepSeek-R1 固定稿分数，仍不能恢复按作者设定抽样的三份交付，或把 8 个开发画像扩大成论文总体。旧 DeepSeek 路由失败不能证明今天仍不可用；旧 115 个配对位置属于 Gate/Selectivity 的成稿。[版本与条件](../../qamc_protocol_alignment/AUTHOR_PROTOCOL_VERSIONS.json) · [原固定案卷覆盖](../bench_author_fixed_answer_v1/README.md)
- **PersistBench。** 本轮 14 个跨域和 10 个迎合根各一份交付，10 个有益使用根各一份。锁定的 Inspect 协议把三次独立 epoch 放在风险任务的整个生成与评分流程，取最大风险评级；有益使用只需一次。即使现成首抽全部经正确 Kimi 评审，也只覆盖 34/82 个输出槽，还缺 48 个独立风险交付及其评分。评委模型/服务/推理配置均须核验。严格 Inspect 有益使用以 3 为通过阈值，作者独立聚合脚本计 2 或 3，应单列。[原评分设置与阈值](../persist_author_score_bridge_v1/READOUT.md) · [三次 epoch 的范围](../persist_author_score_bridge_v1/EPOCHS.md)

**最省的一步。** 在新调用只用 Qwen 的约束下，没有能单靠补发评分将这些交付变成三域作者协议成绩的办法。若目标是让论文读者能按相同聚合口径比较，优先在已有的 RPEval 149 道共同有效开发题上，将 General-One 和 RP 重建两侧已绑定的 Detailed 原始评委 JSON 交给同一版作者聚合函数，验证整题 full_match、总 n/m 及整体 Judge 分，按原 151 分配保留缺失与共同集选择。这样不必重新生成或打分，能新增同聚合口径的配对证据；模型与评分模板仍属项目适配。旧 IPE-C 的 213 题已经验证过这条复算路径。[149 题既有双轨参照](../b2_direct_packet_v1/REFERENCE_GROUPS.md) · 原研究仓 `author_protocol_ipe_c_v1/READOUT.md`（公开归档未提供该报告的底层回执）

在原研究仓库根目录运行：

```sh
python3 -B reports/qamc_contextual_match_v2_20261112/b2_author_judge_coverage_v1/audit.py
```
