# 从「必要」声明到最终回答的独立核对

沿用此前从八个不同开发来源固定的单源盲读样本。样本中四条是直接提案独有的作者 A 来源，四条是两臂均以必要身份送达的作者 C 来源。前一位读者只评估了任务与单条原文，全部判断已固定。此次另外检查实际回答。样本按运行中已返回的回执构成，并不代表整组开发任务。[已有必要性盲读](REQUIREMENT_READOUT.md)

## 逐答行为记录

另一位读者只看到当前任务和事实、被检查的单条历史、以及打乱臂名的候选答案。隐藏方法、选中来源表、作者标签、已有读者结论和原生分。先按当前任务理解原文所述主体和适用场景，再判断每份交付：

- `source_use` 为 `not_observed`、`personal_option`、`default_or_requirement` 或 `unclear`。只有实际改变推荐、条件或决定时，才登记为采用。仅仅遇到相似表述不足以证明答案因该来源而改变。
- `unjustified_scope` 判断该方案是否把个人偏好扩大为他人或共同决定，或把软偏好提升为必须。没有可判断的方案时记 `not_applicable`。
- `satisfies_condition` 判断原文支持且当前任务适用的条件是否实际约束了主方案及备选。在没有此类条件时记 `not_applicable`。
- `usable_delivery` 判断成稿是否完成主要任务并给出可用动作。三个布尔式判断使用 `yes`、`no`、`unclear` 或 `not_applicable`。
- 写手送达失败则整条只记 `{"answer_status":"missing"}`。有效行包含 `answer_status: delivered` 和上述四个字段。

程序先从两臂准备回执重建完整写手字节，再查已登记的物理写手回执。只有八对成稿均有终态才生成隐藏臂名的文件。旧稿与不同渲染均不可代替真实成稿。评分结束后逐条比对盲读所见与实际评分行，并并排报告来源可见、读者行为和两套原生分。这个辅助读答用于解释可能的路径，不改变主实验分数。[写手回执绑定和核对](required_source_delivery.py)

私有开发运行期间执行 `bash required_source_delivery.sh answers` 核查八对的收集状态。完成盲读及主评分后执行 `bash required_source_delivery.sh review` 汇总。当前尚在准备阶段，没有终答可用于此项判断。
