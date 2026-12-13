# Question-level checks on the writer comparison

Run `python -B controls.py --sources` to verify the scored packets, answers and intervening stages in the archived profile-switch study. Without the switch the script needs only controls.json. It uses no model calls.

The 20 questions were selected by hash from 102 eligible candidates in a pool of 756 after excluding the formal requests, near duplicates and earlier smoke examples. The first three profiles of each question have a common background and a varying fourth preference. They are also part of the 80-profile study. Do not pool the two studies. Profile text varies with its role.

| Fixed writer and task plan | Exact, off → on | Suitable, off → on | Questions won / tied / lost on exact | Paired 95% interval in percentage points |
|---|---:|---:|---:|---:|
| GLM | 15 → 29 | 60 → 58 | 11 / 8 / 1 | 10.00 to 36.67 |
| DeepSeek | 16 → 34 | 54 → 53 | 12 / 7 / 1 | 15.00 to 45.00 |

Both controls are disabled in Off. On uses the compiled input. The writer, decoding and task plan stay fixed. The veto changes 29 inputs and contributes 10 and 14 net exact successes. Joint projection changes seven others with four net successes for each grader. The remaining 24 have identical inputs, answers and ratings. The percentile bootstrap resamples 20 entire question triples with replacement. Integer convolution evaluates the empirical bootstrap distribution exactly.

For the separate query intervention, keep the profile containing a decisive record unchanged and exchange requests in ten fixed cross-topic pairs. The target appears in 18 original inputs and one exchanged input. Seventeen targets disappear, one remains and two remain absent. The exchanged requests have no reference role. This comparison measures exposure sensitivity.

Each row of controls.json represents one question. The manipulated position and reciprocal partner are zero-based. Exposure gives original and exchanged visibility. Each of three profiles (Ignore, Support, Drive) stores the operation, then the Off and On results in GLM and DeepSeek order. Four binary use decisions precede the suitability bit.
