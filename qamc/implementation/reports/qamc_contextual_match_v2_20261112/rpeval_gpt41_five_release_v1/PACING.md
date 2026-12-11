# Dispatch and terminal-score throughput

December 11, Asia/Shanghai. The continuing 800-assignment GPT-4.1 completion uses a single worker pool shared by generation and Qwen scoring. The earlier run drained its in-flight work and retained 179 terminal assignments before the new pool started. The request and service fingerprints, retries and Retry-After handling are unchanged.

| Operating window | Workers | Configured interval (s) | GPT / Qwen sends | Sends/min | Settled assignments | Valid Micro scores/min | Peak in flight | HTTP 429 / stream errors |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 12:04:40–12:09:40 | 32 | 1.0 | 169 / 92 | 52.2 | 83 | 16.0 | 25 | 0 / 0 |
| 12:12:41–12:17:41 | 48 | 0.8 | 245 / 129 | 74.8 | 129 | 25.6 | 18 | 0 / 0 |

The second window starts 60 seconds after the first new dispatch. Sends are counted from actual transport start timestamps, with all attempts in these windows subsequently resolved. Terminal throughput counts newly persisted method–task outcomes with a valid Micro score: 80 and 128. The other MiniMax recovery queue sent 38 and 0 requests in the respective windows on the shared limiter. Task mix, competing traffic and service response times can also affect the observed increase.
