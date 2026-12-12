# Stability across check depths

All entries are signed differences in percentage points at a 50% multi-request mix. Common uses a single cap across lengths. Adaptive permits a separate depth at each length. Either rule uses the same depths for every system. Assigned results give invalid deliveries zero and allow unresolved outcomes any value in [0,1]. Matched results use five-way valid requests.

## Qwen Matched

| First minus second | One | All | Common | Adaptive | Radius |
|---|---|---|---|---|---|
| QAMC vs DES2GEN | 4.622 | 11.365 | [4.622, 11.393] | [4.622, 11.514] | 16.524 |
| QAMC vs RP | 10.909 | 18.252 | [10.909, 18.326] | [10.909, 18.535] | 43.354 |
| QAMC vs MEMGATE | 10.862 | 17.888 | [10.862, 17.888] | [10.862, 17.941] | 50.000 |
| QAMC vs MEMADAPTER | 18.254 | 21.120 | [18.254, 22.190] | [18.116, 22.274] | 47.376 |
| DES2GEN vs RP | 6.287 | 6.887 | [6.287, 7.017] | [5.096, 8.228] | 50.000 |
| DES2GEN vs MEMGATE | 6.240 | 6.523 | [6.240, 6.523] | [5.424, 7.344] | 37.231 |
| DES2GEN vs MEMADAPTER | 13.632 | 9.755 | [9.755, 13.632] | [9.755, 13.721] | 50.000 |
| RP vs MEMGATE | -0.047 | -0.363 | [-0.577, -0.047] | [-1.407, 0.917] | 0.000 |
| RP vs MEMADAPTER | 7.345 | 2.868 | [2.868, 7.345] | [2.868, 7.345] | 50.000 |
| MEMGATE vs MEMADAPTER | 7.392 | 3.231 | [3.231, 7.392] | [3.231, 7.505] | 21.318 |

## Qwen Assigned

| First minus second | One | All | Common | Adaptive | Radius |
|---|---|---|---|---|---|
| QAMC vs DES2GEN | [4.625, 5.125] | [11.167, 11.667] | [4.625, 11.694] | [4.625, 11.814] | 16.567 |
| QAMC vs RP | 10.747 | 18.000 | [10.747, 18.065] | [10.747, 18.270] | 43.287 |
| QAMC vs MEMGATE | 10.750 | 17.667 | [10.750, 17.667] | [10.750, 17.718] | 50.000 |
| QAMC vs MEMADAPTER | [18.323, 18.657] | [21.167, 21.500] | [18.323, 22.551] | [18.187, 22.634] | 48.232 |
| DES2GEN vs RP | [5.622, 6.122] | [6.333, 6.833] | [5.622, 6.954] | [4.567, 8.109] | 50.000 |
| DES2GEN vs MEMGATE | [5.625, 6.125] | [6.000, 6.500] | [5.625, 6.500] | [4.820, 7.309] | 32.080 |
| DES2GEN vs MEMADAPTER | [13.199, 14.032] | [9.500, 10.333] | [9.500, 14.032] | [9.500, 14.175] | 50.000 |
| RP vs MEMGATE | 0.003 | -0.333 | [-0.536, 0.003] | [-1.335, 0.930] | 0.000 |
| RP vs MEMADAPTER | [7.576, 7.909] | [3.167, 3.500] | [3.167, 7.909] | [3.167, 7.965] | 50.000 |
| MEMGATE vs MEMADAPTER | [7.574, 7.907] | [3.500, 3.833] | [3.500, 7.907] | [3.500, 8.074] | 23.333 |

## GPT-4.1 Matched

| First minus second | One | All | Common | Adaptive | Radius |
|---|---|---|---|---|---|
| QAMC vs DES2GEN | 3.562 | 8.733 | [3.562, 8.802] | [3.290, 9.473] | 13.424 |
| QAMC vs RP | 7.951 | 13.771 | [7.951, 13.793] | [7.745, 14.234] | 38.120 |
| QAMC vs MEMGATE | 14.226 | 18.464 | [14.226, 18.634] | [14.028, 19.644] | 50.000 |
| QAMC vs MEMADAPTER | 25.536 | 27.495 | [25.536, 29.602] | [24.928, 29.781] | 50.000 |
| DES2GEN vs RP | 4.389 | 5.038 | [4.389, 5.038] | [3.695, 5.680] | 50.000 |
| DES2GEN vs MEMGATE | 10.664 | 9.731 | [9.682, 11.169] | [8.001, 12.628] | 50.000 |
| DES2GEN vs MEMADAPTER | 21.974 | 18.762 | [18.762, 22.764] | [18.422, 22.933] | 50.000 |
| RP vs MEMGATE | 6.275 | 4.693 | [4.693, 6.343] | [3.641, 7.650] | 50.000 |
| RP vs MEMADAPTER | 17.585 | 13.724 | [13.724, 17.938] | [13.724, 18.510] | 50.000 |
| MEMGATE vs MEMADAPTER | 11.310 | 9.031 | [9.031, 11.595] | [8.700, 12.013] | 50.000 |

## GPT-4.1 Assigned

| First minus second | One | All | Common | Adaptive | Radius |
|---|---|---|---|---|---|
| QAMC vs DES2GEN | [-6.706, -5.540] | [1.167, 2.333] | [-6.706, 2.367] | [-6.856, 2.651] | 0.000 |
| QAMC vs RP | [6.942, 8.942] | [11.167, 13.167] | [6.942, 13.183] | [6.431, 13.694] | 38.139 |
| QAMC vs MEMGATE | [12.452, 13.785] | [15.667, 17.000] | [12.452, 17.225] | [12.063, 18.152] | 50.000 |
| QAMC vs MEMADAPTER | [16.344, 17.510] | [21.167, 22.333] | [16.344, 23.476] | [16.194, 23.673] | 50.000 |
| DES2GEN vs RP | [13.649, 14.482] | [10.000, 10.833] | [9.963, 14.482] | [9.454, 15.028] | 50.000 |
| DES2GEN vs MEMGATE | [19.158, 19.324] | [14.500, 14.667] | [14.463, 19.324] | [14.024, 19.895] | 50.000 |
| DES2GEN vs MEMADAPTER | 23.050 | 20.000 | [20.000, 24.243] | [19.806, 24.335] | 50.000 |
| RP vs MEMGATE | [4.676, 5.676] | [3.667, 4.667] | [3.667, 5.839] | [2.620, 6.982] | 43.009 |
| RP vs MEMADAPTER | [8.568, 9.401] | [9.167, 10.000] | [8.568, 11.733] | [7.403, 12.578] | 50.000 |
| MEMGATE vs MEMADAPTER | [3.726, 3.892] | [5.333, 5.500] | [3.726, 6.418] | [2.966, 6.938] | 37.394 |

Radius is the distance in percentage points from a 50% mix to the nearest tie under any adaptive rule or allowed completion, capped at 50. Zero denotes no strict guarantee at the center.

## Extremal checks and perturbations

- Matched Qwen QAMC vs DES2GEN: up to 13 paired answer regrades cannot reverse the ranking at the central mix.
- Matched Qwen RP vs MEMGATE, min depth by length 1 to 10: [1, 1, 2, 3, 5, 1, 3, 1, 9, 1]
  Thresholds checking one through length t then all, t=1 to 10 (pp): -0.363, -0.363, -0.307, -0.307, 0.774, 0.380, 0.042, -0.085, -0.047, -0.047
- Matched Qwen RP vs MEMGATE, max depth by length 1 to 10: [1, 1, 1, 1, 1, 6, 7, 5, 4, 1]
  Thresholds checking one through length t then all, t=1 to 10 (pp): -0.363, -0.363, -0.307, -0.307, 0.774, 0.380, 0.042, -0.085, -0.047, -0.047
- Matched GPT-4.1 QAMC vs DES2GEN: up to 7 paired answer regrades cannot reverse the ranking at the central mix.
- Assigned GPT-4.1 QAMC vs DES2GEN, min by cap 1 to 10 (pp): -6.706, -2.984, -0.850, 0.065, 0.493, 0.731, 1.034, 1.200, 1.183, 1.167
- Assigned GPT-4.1 QAMC vs DES2GEN, max by cap 1 to 10 (pp): -5.540, -1.817, 0.317, 1.231, 1.660, 1.898, 2.200, 2.367, 2.350, 2.333
