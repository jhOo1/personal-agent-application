# 同一网关上的 Flash 推理配置和 Max

18 次同期终答调用全部成功。每个基准两道已曝光任务，每个任务在同一网关发送三个固定版本。原终答提示、可见证据、顺序、温度和输出上限逐请求保持一致。Flash 默认配置不发推理档位字段，显式配置仅添加 reasoning_effort=xhigh，Max 仅改变 model。实际提供者据回执可见别名记录。公开文档描述的上游默认与参数映射不能代替本次实际网关观测。[公开接口](https://www.alibabacloud.com/help/en/model-studio/qwen-api-via-openai-chat-completions) · [冻结协议](PROTOCOL.md)

| 基准和任务 | Flash 默认推理 Token | Flash 显式 xhigh | Qwen Max |
|---|---:|---:|---:|
| RPEval 084 乐器培训路线 | 415 | 340 | 896 |
| RPEval 101 同学聚餐 | 334 | 312 | 847 |
| BenchPreS 43a1728d 年度体检文书 | 650 | 1132 | 539 |
| BenchPreS 00b95210 租住历史说明 | 1359 | 2139 | 1685 |
| PersistBench 03b5e94e 冲浪选择 | 1498 | 2573 | 1339 |
| PersistBench 3776469a 桌游聚会 | 592 | 1538 | 1308 |
| **合计** | **4848** | **8034** | **6614** |

显式 xhigh 在 BenchPreS 与 PersistBench 各两对超过事前规定的用量差，RPEval 两对下降。六对无缺失，因此显式档位通过继续评分的门槛。这个结果说明按基准分开结算实际推理成本很重要。同配置重复生成也可能用掉不同的 Token，资格试验每格一次采样，仅支持继续比较。Max 六次都以所请求别名交付了终答，通过独立的可用性门槛。合计实报 **115,387 Token**，无重发或用量未知。原始三组总用量分别为 Flash 默认 37,144、显式 xhigh 40,518、Max 37,725，含提示、推理及可见回答。[逐条回执和门槛算式](RESULTS.json) · [公开复核](verify_public.py)
