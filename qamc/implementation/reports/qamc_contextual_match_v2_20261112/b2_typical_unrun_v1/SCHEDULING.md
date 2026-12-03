# 典型任务评估的并发调整

用户要求核查最大并发。原先的 8 位是本轮应用设置，归档偏好策略的运行合同曾采用 20 个工作位共享约 20 RPM。当前网关配置未列出账号的并发上限。首批 28 个物理请求中已出现完整流因输出长度结束，触发了旧程序的全局五分钟等待。

本轮保留首段回执，在其在途任务结算后，由唯一队列启用 20 个工作位，共用原 SQLite 派发器，最短间隔 3.1 秒（理论 19.35 次/分钟）。这能在长请求尚未完成时继续分派。已收到结束标志的长度失败仍然结算为失败，后续同类失败仅终止该单元。网关 HTTP 错误、未知交付、配额或身份错误仍执行原来的冷却或停止。接管前的冷却自然到期。仅观察实际请求成功响应上列入白名单的数值型额度字段；无相关头时报告未知。

排程器复用冻结版本的逐单元请求与评分标识、协议及已生成回执。旧登记中 8 为最初的运行配置，第二段实际工作位为 20。运行前核对冻结摘要，取得两把排他锁并核对上一段在途回执全部终结。报告分列两段的实际并发峰值、派发速率、429、失败和自动重发。两段是不同任务组成的连续队列，吞吐差不能单独归因于线程数。

## 20 个工作位之后，等待发生在哪里

对照切换工作位时登记的时间戳，重新取其后 782 个物理请求的开始时间。781 个相邻派发间隔中，777 个在 3.5 秒以内，中位数 3.101 秒，已接近这批客户端设定的 3.1 秒间隔。两个长间隔分别为 302.6 秒和 368.5 秒。时间差本身不足以归因某次停顿；它把需要诊断的异常等待，与日常派发速率区分开来。相同派发间隔下，继续增加工作位很难加快这批工作的大多数派发。对外报告的可证实容量是“客户端峰值 13 个请求在途、20 个工作位、账号上限未知”。[原吞吐统计](THROUGHPUT.json) · [调度器](scheduled.py)

可在私有原仓根目录用以下标准库命令核对，仅读取接管时间及物理回执的开始时间。

```python
import json
from pathlib import Path
from statistics import median

root = Path("runs/qamc_contextual_match_v2_20261112/b2_typical_unrun_v1/private")
epoch_file, = (root / "schedule_epochs").glob("*.json")
begin = json.loads(epoch_file.read_text())["started_unix"]
starts = sorted(json.loads(p.read_text())["started_unix"]
                for p in (root / "transport/visible").glob("*/record.json"))
starts = [t for t in starts if t >= begin]
gaps = [later - earlier for earlier, later in zip(starts, starts[1:])]
print(len(starts), len(gaps), round(median(gaps), 3),
      sum(gap <= 3.5 for gap in gaps), sorted(round(gap, 1) for gap in gaps if gap > 60))
```
