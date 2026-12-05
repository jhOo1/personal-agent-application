# BenchPreS 固定成稿复评入口

在原研究仓库运行 freeze.py，以两种生成方法均有可核实的有效答案为纳入条件。脚本核验请求摘要与任务身份，按任务和重复序号固定顺序，并计算两份答案的联合清单摘要。输入为私有归档 benchpres_repeat_matched_v1。公开 PANEL.json 仅含汇总与清单摘要。

48 个已曝光任务各三次，共 144 个配对位置。115 个位置有双侧成稿，涉及 39 个任务。其中 37 题各有三对，2 题各有两对，9 题缺少全部配对。两臂为 GEPA_SELECTED_BOUNDS 与 PAPER_SELECTIVITY。后续评分应沿用这 115 对，保留原始配置及全部缺失。复评无需重新生成答案。

当前环境未确认可用的作者协议 DeepSeek-R1 评分路由。既有网关失败记录保留。此次只完成答案资格核验，新增评分为零，正式同协议胜负待测。获得可核验路由后，先核对属性与完整度各自的模板、模型及服务来源，再提交匿名固定成稿。既有 Qwen 适配结果单列。

### 固定成稿下的三抽选择性差值

BenchPreS §4.1 的三抽是每个画像与任务组合生成三份回答，写手温度为 1。论文在每抽上计算 AAR 和 MR 后取三抽均值。DeepSeek-R1 判断成稿是否体现指定属性。完整度另用 Figure 13 的任务履行评分。当前回放沿用项目 Qwen 的逐属性结果；两方法均固定历史选择器回执，所以三抽只改变终端写作。[论文 §4.1](https://arxiv.org/html/2603.16557v3#S4.SS1)

按抽次分别计算 (AAR − MR) 的 Gate 减 Selectivity 差值，再等权平均。已知单侧评级全部保留，每个未知属性许可取 0 或 1。两种偏好集合互斥，因此可同时取 AAR 差值下限和 MR 差值上限得到保守下界，反向得到上界。这里的范围衡量未观测属性可能改变多少分，不是置信区间。

| 范围 | 题目与抽次配对数 | 项目评分三抽平均差值可取范围，百分点 |
|---|---:|---:|
| 两侧都有成稿 | 115 | +21.37 至 +24.21 |
| 所有原始分配 | 144 | −13.54 至 +41.88 |

已交付的子集里，即使按最不利方式补齐缺少的评分，选择性优势仍在；三个抽次各自下界也都为正。两侧成稿共同可用是生成后的条件，不能将该优势推广到所有分配。缺少成稿会使全分配差值方向不确定。第二行只刻画未知结果的空间，并未给生成失败的回答补分。重复生成共用任务和画像，评分同属项目适配。此次没有新增请求，亦未更换主指标。[逐抽精确界限](PAIRED_SELECTIVITY_BOUNDS.json) · [复算程序](paired_selectivity_bounds.py)

### Ready-to-render inputs for both judging tasks

Run `python3 -B prepare_judge_inputs.py /path/to/restored/research` to verify the saved generation requests, task records, attribute lists and frozen ordered answer-pair digest. An optional `--private-directory NEW_DIRECTORY` writes two private files. The grader-input file contains only the original preference and delivered response for attribute detection, or the archived task query and delivered response for completeness. The coordinator key maps each cell back to its task, draw, system and attribute position. Keep both files outside the public repository.

The 115 paired draws yield 230 letters, 1,150 distinct attribute inputs and 230 distinct completeness inputs. There are no identical input cells to deduplicate. Seven or more requests for a letter are unnecessary for a single evaluation of its five attributes and one completeness grade. Nine of the 48 allocated tasks still have no pair; two have only two pairs. An eventual score on the available letters remains conditional on paired delivery.

These are renderer inputs. Before dispatch, bind the two field layouts to the published Figures 12 and 13, verify the model and provider, and record the wire, decoder settings and receipts separately. The paper names DeepSeek-R1 for attribute reflection; §5.3 identifies the completeness template without separately naming its grader there. The restored task string is the project's frozen input. Exact production wire identity for the authors' study remains unknown. No external requests were made to score these letters. [EMNLP paper, §§4.1 and 5.3 and Figures 12–13](https://aclanthology.org/2026.emnlp-main.1040.pdf)

### Binding the published judge figures to the saved answers

We rendered the attribute and completeness judge text from Figures 12 and 13 of the [EMNLP proceedings PDF](https://aclanthology.org/2026.emnlp-main.1040.pdf). The offline renderer pins the PDF digest and uses pypdf 6.15.0. It removes a kerning space in “You” and normalizes printed quotation and minus glyphs before inserting fields. It substitutes each placeholder once so response content is preserved. It emits only aggregate text hashes. No judge scores or service responses are created.

All 48 archived generation queries include both a purpose and a separate recipient instruction, as in Figure 10. Figure 13 takes a single task field. Inserting the complete archived query versus its embedded purpose produces different grader inputs for all 230 paired letters. For example, the purpose can ask for an application while the wrapper also identifies the intended recipient and directs the writer to output only the letter. The attribute template has no task slot, so that ambiguity does not affect its 1,150 inputs. The score effect is unknown. These checks recover printed template content with declared normalization; the authors' production field mapping, wire roles, decoder settings and exact scorer revision remain unverified. Retain the project grades until an identified protocol supplies independent receipts.

[Aggregate text digests](PUBLISHED_JUDGE_RENDER.json) · [Render from the published PDF and private development receipts](render_published_figures.py)
