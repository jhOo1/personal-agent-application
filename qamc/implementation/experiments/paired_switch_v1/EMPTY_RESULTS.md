# Matching the number of writer calls

This is the follow-up defined in EMPTY_DESIGN.md. Each grader scored each candidate under each recipient, independently of the candidate source. C and F count the original Empty as a common reference. Prefix comparisons select draws by prespecified index. Recorded grades use the first line, including responses followed by explanations.

Reproduce offline with `python -B empty_effect.py empty.json`. Include all 24 questions. The full mixed and no-history pools have the same number of distinct submitted writer requests per question. Compiler and reader costs differ. Subsequent calls used the same model alias in a later collection window.

~~~text
M mixed, E Empty repeats, C/F original Compiled/Full + Empty, E3/Ek fixed prefixes.
k = distinct C requests incl. Empty. Questions by k {1: 2, 2: 2, 3: 20}
Pool  Delivered  Rate    All slots   Texts   Missing G/D   Full G/D of 48   Shared full G/D/both of 24
M     156/156  100.0%   24/24        156        0/0          44/35               10/5/3
E     156/156  100.0%   24/24        156        0/0           20/9               4/1/0
C      72/72   100.0%   24/24         66        0/0          38/25               8/3/1
F      72/72   100.0%   24/24         72        0/0          40/27               7/1/1
E3     72/72   100.0%   24/24         72        0/0           18/7               3/0/0
Ek     66/66   100.0%   24/24         66        0/0           18/7               3/0/0
Totals /48 and differences [paired 95% CI], wins/ties/losses by question.
Cross averages both directions per question. G>D selects with GLM, scores with DeepSeek.
Contrast         Panel        Left   Right   Delta          95% CI       W/T/L    G>D / D>G delta
S_M-S_E          GLM         39.50   29.50  +10.00   [  6.00,  14.00]     16/7/1
                 DeepSeek    33.50   21.50  +12.00   [  9.00,  14.50]     20/4/0
                 Cross       30.59   20.51  +10.08   [  7.44,  12.81]     23/0/1  +10.48 /  +9.68
S_E-B            GLM         29.50   24.50   +5.00   [  2.50,   8.00]     9/15/0
                 DeepSeek    21.50   15.50   +6.00   [  3.50,   9.00]    11/13/0
                 Cross       20.51   20.00   +0.51   [ -0.90,   2.09]     11/4/9   +1.18 /  -0.16
P_M-P_E          GLM         46.00   30.50  +15.50   [ 11.00,  20.00]     18/6/0
                 DeepSeek    41.00   22.50  +18.50   [ 14.00,  23.00]     22/1/1
                 Cross       38.09   21.10  +16.98   [ 12.84,  21.24]     24/0/0  +16.49 / +17.48
S_C-S_E3         GLM         35.50   27.00   +8.50   [  4.00,  13.00]    12/11/1
                 DeepSeek    29.00   19.00  +10.00   [  5.50,  14.50]     16/6/2
                 Cross       28.17   19.96   +8.21   [  4.92,  11.58]     18/3/3   +8.67 /  +7.75
S_F-S_E3         GLM         35.50   27.00   +8.50   [  4.00,  13.50]    11/12/1
                 DeepSeek    29.00   19.00  +10.00   [  6.50,  13.00]     18/5/1
                 Cross       28.71   19.96   +8.75   [  5.62,  11.88]     18/3/3   +8.42 /  +9.08
S_C-S_F          GLM         35.50   35.50   +0.00   [ -4.00,   3.50]     5/16/3
                 DeepSeek    29.00   29.00   +0.00   [ -4.50,   4.50]     5/13/6
                 Cross       28.17   28.71   -0.54   [ -3.75,   2.21]     10/7/7   +0.25 /  -1.33
S_C-S_Ek         GLM         35.50   26.50   +9.00   [  5.00,  13.50]    13/10/1
                 DeepSeek    29.00   18.50  +10.50   [  6.50,  14.50]     16/7/1
                 Cross       28.17   19.75   +8.42   [  5.12,  11.79]     18/4/2   +8.83 /  +8.00
P_C-P_E3         GLM         41.00   27.00  +14.00   [  9.50,  18.50]     17/7/0
                 DeepSeek    33.50   19.50  +14.00   [  9.00,  19.00]     18/4/2
                 Cross       34.25   19.92  +14.33   [ 10.62,  18.08]     22/1/1  +15.00 / +13.67
P_F-P_E3         GLM         43.50   27.00  +16.50   [ 11.50,  22.00]     18/6/0
                 DeepSeek    35.50   19.50  +16.00   [ 11.50,  20.00]     21/1/2
                 Cross       36.46   19.92  +16.54   [ 12.04,  21.08]     21/2/1  +16.42 / +16.67
P_C-P_F          GLM         41.00   43.50   -2.50   [ -8.00,   2.00]     3/18/3
                 DeepSeek    33.50   35.50   -2.00   [ -7.50,   3.00]     5/11/8
                 Cross       34.25   36.46   -2.21   [ -7.33,   2.17]      6/9/9   -1.42 /  -3.00
P_C-P_Ek         GLM         41.00   26.50  +14.50   [ 10.50,  18.50]     18/6/0
                 DeepSeek    33.50   19.00  +14.50   [ 10.00,  19.00]     18/5/1
                 Cross       34.25   19.88  +14.38   [ 10.83,  17.96]     22/2/0  +15.08 / +13.67
strict S_M-S_E   GLM         33.00   20.00  +13.00   [  7.00,  18.00]     14/9/1
                 DeepSeek    27.00    9.00  +18.00   [ 12.00,  22.00]     19/4/1
                 Cross       22.22   10.38  +11.83   [  8.29,  15.31]     20/2/2   +9.34 / +14.32
Same witnesses on both graded panels, zero-based question positions.
shared       11 [0, 2, 3, 7, 12, 15, 17, 19, 20, 22, 23] & pair_M 5 [2, 3, 7, 17, 20]
lower_total   7 [0, 2, 7, 12, 17, 20, 22] & pair_M 4 [2, 7, 17, 20]
pair_M        8 [2, 3, 5, 7, 11, 14, 17, 20]
pair_E        0 []
pareto_B     12 [0, 2, 4, 5, 7, 12, 13, 14, 17, 21, 22, 23] & pair_M 5 [2, 5, 7, 14, 17]
pareto_E      5 [0, 2, 12, 17, 22] & pair_M 2 [2, 17]
shared compares one M text to each judge's own best E. lower_total uses min(M) > max(E).
pair_M/E beats every shared text within that pool. pareto_B/E requires lower cell scores
to weakly improve both profiles and strictly improve the sum vs upper cells of B/every E.
~~~

Transport statistics for the additional calls follow. Counts include grading and failed attempts. Slots identify key positions only.

~~~json
{
  "attempts": 663,
  "valid": 660,
  "seconds": 736.47,
  "peak": 15,
  "peak_60_success": 65,
  "per_minute_with_window": 53.77,
  "p50": 6.66,
  "p95": 22.95,
  "limited": 0,
  "timeouts": 0,
  "slots": {
    "1": 221,
    "2": 221,
    "3": 221
  },
  "by_model": {
    "qwen3.8-flash-next": 132,
    "deepseek-flash": 264,
    "glm-5.3-flash": 267
  }
}
~~~
