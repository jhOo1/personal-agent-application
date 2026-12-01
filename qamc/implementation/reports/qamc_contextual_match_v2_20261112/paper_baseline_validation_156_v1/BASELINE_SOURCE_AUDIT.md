# 论文强对手与实现来源核验

核验日期2026-11-14。主表不是只与内部Gate比较。以下是当前可运行证据和边界；完整脚本/Prompt/提交哈希单独固定，不用第三方博客认证发表状态。

|对象|一手来源与状态|本阶段真实实现|必须区分|
|---|---|---|---|
|BenchPreS|[EMNLP2026正式论文](https://aclanthology.org/2026.emnlp-main.1040/)|固定原始公开画像/任务与MR/AAR/完整度提示，本阶段共同Qwen评分|不是直接拿Qwen子集分减论文其他模型的全量分|
|PersistBench/GEPA|[ICML2026 PMLR正式论文](https://proceedings.mlr.press/v306/pulipaka26a.html)、[作者v2第6节及附录O](https://arxiv.org/html/2602.01146v2)|完整作者GEPA发布政策和纯renderer，未重训优化器；全部共同候选|Qwen FR@1与Kimi/provider及重复采样原协议不同；原生/适配分表|
|RP-Reasoner|[作者RPEval论文](https://arxiv.org/abs/2601.16621)、[公开代码](https://github.com/XueyangFeng/RPEval)|两个估计器、秩聚合和原文+策略生成的既有论文机制重建；保存154个完整回答|自有zero-shot模板，不伪称逐字作者实现；本次一手未核实会议归属|
|MemAdapter|[作者实现](https://github.com/DEEP-JLU/MemAdapter)、[arXiv2610.05162](https://arxiv.org/abs/2610.05162)|固定6b517dc作者三阶段完整Prompt/纯builders，保存152回答，无新预处理|作者明确三阶段；本阶段模型和输入提供边界受控，不重建其检索；仅证实预印本状态|
|Des2Gen|已有论文来源及固定二元Apply/Suppress标签注入实现，保存150回答|完整自有适配生成Prompt，不用我们短Actor替代|不是完整ABIDE/logit校准或已核实作者逐字代码，预印本/会议状态不能混写|

所有完整系统旧156中共有456可用回答/468记录，467条Actor请求存在；生成失败原样保留。另47个旧PersistGEPA记录继承，不因存在成功替代记录而换掉指定失败。逐一重建实际Actor请求，并核对共同Query/事实/原文顺序及Qwen4096/temp0。两个旧实验service签名一致。没有按旧评分挑“好缓存”。

GEPA的强处是已有条件使用和防迎合规则，不能拿弱通用“请个性化”提示代表论文对手。MemAdapter是已有三阶段作者实现，不是我们发明的Allow/Deny或临时提示；边界卡属于方法预处理，不是重跑用户Writer或永久Store。RP-Reasoner完整机制重建仍是适配，与作者原生得分不可直接等同。真实缺陷/未发布代码明确标记，不借此删掉能运行的强对手。

评分保留当前共同Qwen版本，原分参考与新分分开。只扩已曝光开发集，不把这156称完整官方600/390/500；不为凑独立新来源造样本。原论文图示本身包含占位符，故本项目Judge对占位符的扣分需要具体区分可得信息遗漏与本来不可得，不能自动当幻觉或任意重写原生分。

下一步的论文SOTA验收必须用冻结方法、正式评测范围与强对手共同协议；公开论文表格数值仅作参考。现阶段实际对手测量先运行，不因会议归属或原生provider待核实阻塞端到端比较。
