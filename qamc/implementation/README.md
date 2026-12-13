# QAMC 代码快照

从实验工作区提交 `fd8b855be` 导出 `src/`、`prompts/`、依赖声明、锁文件，以及 CDC、DCR、DREW 的三个实验入口。完整运行依赖原实验目录中的历史配置、模块和回执。见[恢复说明](../MIGRATION.md)。

## 新任务调用中科大模型

新实验统一通过 [USTC 客户端](src/qamc/ustc.py) 调用模型，优先使用 `deepseek-flash`（默认）、`glm-5.3-flash` 和 `qwen3.8-flash-next`。执行实验时分别记录生成和评分所用的模型 ID。复现历史结果时参照下方的[论文实验配置](#论文实验配置)，原实验脚本保留各自的网关和模型设置。

客户端只依赖 Python 标准库。默认读取 `USTC_API_KEY` 和可选的 `USTC_API_KEY_2`、`USTC_API_KEY_3`，Windows 上也会查找同名用户环境变量。空缺和重复的附加 Key 会自动跳过。显式传入 `USTCClient(api_key=key)` 时只使用指定的 Key。请勿把密钥写入代码或提交到仓库。

在本目录下运行以下命令。

```powershell
python -B scripts/ustc.py models
python -B scripts/ustc.py chat "用一句话解释向量检索"
python -B scripts/ustc.py chat "用一句话解释向量检索" --model qwen3.8-flash-next
python -B scripts/ustc.py chat "用一句话解释向量检索" --model glm-5.3-flash
python -B scripts/ustc.py batch "解释召回率" "解释精确率" "解释 F1" --model qwen3.8-flash-next
```

临时使用附加 Key 时，在 `batch` 或 `bench` 前加 `--ask-second-key` 或 `--ask-third-key`，按提示输入即可，不写入磁盘。Python 中也可用 `USTCClient(second_api_key=key2, third_api_key=key3)`。

在已安装 qamc 或设置了 `$env:PYTHONPATH = "src"` 的 Python 环境中，共用一个客户端即可并行调用。选择所有 Key 均已授权的模型。每条输入分给一个 Key，返回顺序与输入一致。单条 `chat()` 只发给一个模型。

```python
from qamc.ustc import USTCClient

client = USTCClient()
answers = client.chat_many(["解释召回率", "解释精确率", "解释 F1 分数"],
                           model="qwen3.8-flash-next", system="请简短回答。")
print(client.request_counts)  # 按 Key 顺序统计本实例的请求次数，包括重试
```

`chat()` 只返回最终文本。多轮对话可调用 `client.complete(messages, model="glm-5.3-flash", max_tokens=2048)` 获取非流式响应，包括 `usage` 和 `choices`。保存实验结果时只提取需要的字段，避免记录完整推理内容。

### 限额等待与恢复

客户端默认按 ¥30/3 小时、¥70/12 小时、¥100/24 小时处理各 Key 的预算窗口，实际额度以平台为准。共用一个 `USTCClient` 实例，轮流向可用的 Key 分配任务。收到 HTTP 429 或明确标出预算窗口的 402、403 后，仅暂停对应 Key。已被限流的请求等待后使用原 Key 重试，其余可用 Key 继续接收新任务。所有 Key 都在等待时，新任务等到其中之一可用。其他实例和进程各自计时。客户端不根据 token 数估算账户余额。

- 优先使用平台返回的 `Retry-After` 或错误信息中的 `retry_after_seconds`、`retry_after`。
- 未给出恢复时间时，按识别出的预算窗口从报错时起等待 3、12 或 24 小时。若只知道预算不足，先等 3 小时再试。这是保守估计，实际额度可能提前恢复。
- 普通 429 从 61 秒开始逐次加倍，最长单次等 3 小时。网络超时、普通鉴权错误和服务端异常直接报错，避免重复提交。
- 并发测试命令 `bench` 使用 `wait_on_limit=False`，保留真实限流结果。正常调用默认开启等待。

### 并发与复测

每个 Key 默认限制为 20 并发和每分钟 20 次请求，为每分钟的请求窗口预留 1 秒余量。两个 Key 最多同时调度 40 条请求，三个 Key 最多 60 条。若还在其他地方使用同一个 Key，可调低 `USTCClient(rpm=15, concurrency=5)` 的参数，参数分别作用于每个 Key。

以下第一条命令只跑离线测试。第二条会实际消耗额度，建议在 Key 空闲超过一分钟后运行。

```powershell
python -B -m unittest discover -s tests -v
python -B scripts/ustc.py bench --models deepseek-flash qwen3.8-flash-next glm-5.3-flash --levels 1 5 20
```

每个模型每档发送一批随机校验码，逐条核对回答，批次间隔 62 秒。完整复测共 78 次请求，任一批次出现错误后停止后续批次。每行 JSON 记录该批请求数、客户端重叠调用峰值、结果计数、整批耗时、正确回答的延迟中位数和 P95，以及接口报告的 token 总量。客户端重叠调用数无法反映服务端内部排队情况。

### 2026-12-12 短请求实测

首次验证要求各模型单独返回 `OK`。随后分别以 5 和 20 并发校验随机码，输出上限 256 tokens。5 并发的三批共用一个分钟窗口，20 并发的三批各自独占一个窗口。下表单位为秒，P95 采用最近秩法。

| 模型 | 单次耗时 | 5 并发整批 | 20 并发整批 | 20 并发中位数 | 20 并发 P95 | 总正确数 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `deepseek-flash` | 2.12 | 1.640 | 8.672 | 0.414 | 8.640 | 26/26 |
| `qwen3.8-flash-next` | 0.33 | 0.563 | 0.812 | 0.704 | 0.782 | 26/26 |
| `glm-5.3-flash` | 2.03 | 2.781 | 2.657 | 1.344 | 2.203 | 26/26 |

以上为单 Key 测试。另用 `qwen3.8-flash-next` 测试多个 Key 同时调用，每个 Key 各 20 个随机码请求。

| Key 数 | 正确数 | 整批耗时（秒） | 中位数（秒） | P95（秒） |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 40/40 | 2.672 | 0.875 | 2.625 |
| 3 | 60/60 | 3.265 | 1.500 | 2.594 |

三个 Key 配置好后，可运行 `python -B scripts/ustc.py bench --models qwen3.8-flash-next --levels 60` 复测。`requests_per_key` 和 `correct_per_key` 分别列出各 Key 的请求数和正确数。每档只跑了一批，结果仅适用于本次短请求，长上下文、持续吞吐量和任务质量需分别评估。

### 2026-12-12 三 Key 短请求复测

每个模型独立发一批，三把 Key 各 20 个校验码请求，每批间隔至少 62 秒。客户端观察到的峰值均为 60。这是当前配置上限，不能据此推断服务端极限或长答案吞吐量。

| 模型 | 正确数 | 整批耗时（秒） | 中位数（秒） | P95（秒） |
| --- | ---: | ---: | ---: | ---: |
| `deepseek-flash` | 60/60 | 3.969 | 0.704 | 2.516 |
| `glm-5.3-flash` | 60/60 | 12.282 | 2.946 | 3.954 |
| `qwen3.8-flash-next` | 60/60 | 5.391 | 1.195 | 4.953 |

## 论文实验配置

[v4.1 论文](../manuscript/revisions/v4.1/QAMC_Revised.pdf)和实验汇总统一使用 **Qwen3.8-Flash**。历史网关的 `qwen3.8-flash` 和中科大 API 的 `qwen3.8-flash-next` 都对应这一名称，统计时计为同一个骨干。下表和运行日志保留实际调用的模型 ID。作者确认，双裁判表两个生成模型的 GLM 评分均由 GLM-5.3-Flash 给出。原始回执和其他开发实验保留原标签。

| 实验 | 表号 | 生成模型 | 评分模型 |
| --- | --- | --- | --- |
| RPEval 五方法主实验 | 1、7 | [`qwen3.8-flash`](reports/qamc_contextual_match_v2_20261112/rpeval_release_five_v1/READOUT.md)、[`gpt-4.1`](reports/qamc_contextual_match_v2_20261112/rpeval_gpt41_five_release_v1/PROTOCOL.md) 分别执行 | `qwen3.8-flash` |
| RPEval 单偏好与多偏好分析 | 4、8 | `qwen3.8-flash` | `qwen3.8-flash` |
| [RPEval 读取否决与联合投影消融](reports/qamc_contextual_match_v2_20261112/rpeval_qwen_release_components_v1/PROTOCOL.md) | 5、10 | `qwen3.8-flash` | `qwen3.8-flash` |
| RPEval 双裁判比较 | 9 | 复用两个生成模型的回答 | `qwen3.8-flash`、`glm-5.3-flash` 分别评分 |
| [BenchPreS 主实验](reports/qamc_contextual_match_v2_20261112/benchpres_release_complement_v1/PROTOCOL.md)与[选择、加粗消融](reports/qamc_contextual_match_v2_20261112/benchpres_qwen_release_components_v1/PROTOCOL.md) | 2、6、11 | `qwen3.8-flash` | `qwen3.8-flash` |
| [PersistBench 主实验](reports/qamc_contextual_match_v2_20261112/persist_memadapter_eligible_qwen_v1/READOUT.md) | 3 | `qwen3.8-flash` | `qwen3.8-flash` |
