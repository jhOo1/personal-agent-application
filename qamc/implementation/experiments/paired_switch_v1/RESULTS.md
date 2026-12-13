# When does separate advice improve on one shared text?

The 24 questions each carry two profiles. Totals use 48 profile assignments. The common pool contains Empty and the two outputs of each method, deduplicated within question. B uses Empty, S chooses one shared text, P chooses separately, A evaluates actual deliveries. The maxima use the measured grades. They are diagnostics of this finite pool.

Across 156 texts, each judge has 312 rating cells. Missing grades in GLM and DeepSeek order are [34, 0]. The two judges disagree on 108 observed cells. Undelivered profile assignments by arm are empty 0, full 0, prior 1, records 0, compiled 0.

The lower score takes the minimum per text and profile before computing maxima. The graded scale gives half credit for partial suitability. Strict gives credit only for full suitability. Brackets give 95% paired percentile bootstrap intervals in total score units over 10,000 resamples of whole questions with seed 47024. Each local pool uses only Empty and the two outputs of that method.

## GLM on the graded scale

B 21.5, S 38, P 45. S−B 16.5 [12.5, 20.5]. P−S 7 [4.0, 10.5] across 11 questions with a positive gap.

|Method|A|A−S|Above / equal / below S|Compiled minus method|Swapped|Local S / P|
|---|---:|---:|---:|---:|---:|---:|
|full|41|+3 [-2.0, 8.0]|9 / 11 / 4|-3 [-9.5, 2.5]|19|34 / 42|
|prior|41.5|+3.5 [-1.0, 8.0]|9 / 11 / 4|-3.5 [-9.5, 1.5]|15.5|34 / 43.5|
|records|38|+0 [-5.5, 5.0]|7 / 11 / 6|+0 [-3.0, 2.5]|18|31 / 38|
|compiled|38|+0 [-5.5, 5.5]|8 / 10 / 6|—|17.5|33.5 / 39|

## DeepSeek on the graded scale

B 15.5, S 33.5, P 41. S−B 18 [14.5, 21.5]. P−S 7.5 [5.0, 10.5] across 14 questions with a positive gap.

|Method|A|A−S|Above / equal / below S|Compiled minus method|Swapped|Local S / P|
|---|---:|---:|---:|---:|---:|---:|
|full|35.5|+2 [-2.5, 6.0]|10 / 10 / 4|-3 [-8.5, 2.0]|15.5|29 / 35.5|
|prior|33|-0.5 [-3.5, 3.0]|5 / 13 / 6|-0.5 [-4.5, 3.5]|13.5|28 / 33.5|
|records|32|-1.5 [-5.5, 2.5]|6 / 10 / 8|+0.5 [-2.5, 4.0]|16|28 / 32.5|
|compiled|32.5|-1 [-4.5, 2.5]|5 / 13 / 6|—|15.5|29 / 33.5|

## lower on the graded scale

B 13.5, S 31, P 40. S−B 17.5 [14.5, 20.5]. P−S 9 [6.0, 12.5] across 15 questions with a positive gap.

|Method|A|A−S|Above / equal / below S|Compiled minus method|Swapped|Local S / P|
|---|---:|---:|---:|---:|---:|---:|
|full|34|+3 [-0.5, 6.5]|10 / 10 / 4|-2.5 [-8.0, 2.5]|12.5|27.5 / 34.5|
|prior|31.5|+0.5 [-2.5, 3.5]|6 / 13 / 5|+0 [-4.5, 4.5]|7.5|25 / 32.5|
|records|31|+0 [-4.5, 4.0]|8 / 9 / 7|+0.5 [-2.5, 3.5]|13|26.5 / 31.5|
|compiled|31.5|+0.5 [-3.5, 4.0]|7 / 12 / 5|—|10.5|26 / 32|

## GLM on the strict scale

B 15, S 33, P 44. S−B 18 [13, 23]. P−S 11 [6, 16] across 11 questions with a positive gap.

|Method|A|A−S|Above / equal / below S|Compiled minus method|Swapped|Local S / P|
|---|---:|---:|---:|---:|---:|---:|
|full|40|+7 [1, 13]|9 / 13 / 2|-3 [-9, 2]|13|29 / 40|
|prior|40|+7 [1, 13]|9 / 13 / 2|-3 [-10, 4]|12|31 / 41|
|records|36|+3 [-3, 9]|7 / 13 / 4|+1 [-3, 5]|13|28 / 36|
|compiled|37|+4 [-3, 10]|8 / 12 / 4|—|12|29 / 38|

## DeepSeek on the strict scale

B 5, S 27, P 35. S−B 22 [18, 26]. P−S 8 [4, 13] across 8 questions with a positive gap.

|Method|A|A−S|Above / equal / below S|Compiled minus method|Swapped|Local S / P|
|---|---:|---:|---:|---:|---:|---:|
|full|27|+0 [-7, 7]|5 / 15 / 4|-3 [-9, 3]|2|20 / 27|
|prior|21|-6 [-12, 0]|3 / 12 / 9|+3 [-4, 9]|2|17 / 21|
|records|23|-4 [-11, 3]|4 / 12 / 8|+1 [-4, 6]|4|19 / 24|
|compiled|24|-3 [-9, 3]|3 / 15 / 6|—|3|20 / 25|

## lower on the strict scale

B 5, S 24, P 34. S−B 19 [15, 23]. P−S 10 [5, 15] across 10 questions with a positive gap.

|Method|A|A−S|Above / equal / below S|Compiled minus method|Swapped|Local S / P|
|---|---:|---:|---:|---:|---:|---:|
|full|26|+2 [-4, 7]|5 / 16 / 3|-2 [-7, 4]|2|19 / 26|
|prior|20|-4 [-9, 1]|2 / 16 / 6|+4 [-3, 10]|2|17 / 20|
|records|22|-2 [-8, 4]|4 / 14 / 6|+2 [-3, 7]|4|19 / 23|
|compiled|24|+0 [-5, 5]|4 / 16 / 4|—|1|18 / 24|

## Sensitivity to disputed cells

Each range allows either observed score to resolve each disputed cell. Endpoints for different metrics may require different resolutions. See LIMITS.md.

* graded S−B [9.0, 27.0], P−S [4.0, 14.0], Compiled A−S [-7.5, 7.0].

* strict S−B [12, 29], P−S [5, 18], Compiled A−S [-9, 12].
