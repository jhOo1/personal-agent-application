# Which drafts support separate choices?

These post hoc comparisons use the 24 frozen two-recipient questions. They operate on recorded drafts and two model ratings per recipient. Run `python -B choice_witness.py` offline. The principal pool is the union of Empty and all deliveries from Full, Prior Drive, Records and Compiled. An unavailable delivery gets zero. The two people share every common alternative, and a reused text has the same score for a given person wherever it appears.

## Complete grader panels

Run `python -B paired_choices.py` to reconstruct Equation 6 and the Chengdu example. Each grader scores all candidates in the pool. In 8 questions there is a common pair of drafts that beats even the best shared draft for each grader. In 6 of the 8, a single policy and Empty suffice. Direct delivery with Full passes on 6 and Compiled on 3. The following sensitivity analysis allows every grade to vary independently, which changes the single-policy count.

## Decision and reference

Allow each cell to take any value between the two reported ratings. Against any common alternative y, a pair d has worst margin given by the sum of lower(d_i) minus upper(y) over recipients i with a different delivered answer. Reuse cancels. For a given y the same assignment makes this margin smallest for every pair at once. Thus the exact worst margin for a pair chosen in advance uses max over allowed pairs of min over y. Giving the chooser the resolved ratings first uses min over y of max over allowed pairs. These need not coincide. The script tests both expressions by enumerating 2,378 endpoint boards on the main pool and 2,159 across four incremental comparisons.

The shared benchmark always includes the entire question pool, including when the allowed pairs are restricted. One-policy pairs come from the union of four squares, each containing Empty plus that policy's two deliveries with reuse, swapping and fallback. A mixed pair can give each person a draft originally generated for that person. Aliases retain every attribution. Input identity was verified against all 156 original distinct terminal requests. Each maps to one distinct scored answer in its question. The second collection repeats 96 slots across 80 distinct requests. Every repeat differs in wording from the original.

## Observations

* Thirteen questions have a guaranteed increase in total shared utility over Empty. Twelve have a common draft guaranteed to help one recipient without hurting the other. Six of the thirteen also have strictly positive worst-case P−S. Five of these six pass the no-harm condition.
* Eight questions have strictly positive worst-case P−S. Each has a fixed pair of intended-recipient drafts that beats every common option by at least half a point. Four guarantees survive the one-policy restriction. The other four (zero-based 2, 5, 7, 20) require mixing policies in this pool even if selection can follow resolution. The relevant necessity is for a guarantee across all resolutions.
* Actual Compiled deliveries guarantee an advantage in three questions, Full in four, Prior Drive in two and Records in four. Removing each policy from the pairs of intended drafts in turn while retaining all shared alternatives leaves seven, seven, six and eight respectively. The Chengdu example at index 20 uses Prior Drive or the identical Records reply for the first traveler and Compiled for the second.
* With the original parser the same eight and four questions pass each test. If only full credit counts the counts become five and three. Letting each of the 34 formatting exceptions range independently from zero to full credit leaves four with a positive worst-case P−S, three with a fixed pair of intended drafts and one meeting the single-policy criterion.
* On the equal-call extensions the counts for any separate choice and one draw condition are 3 and 3 for Compiled repeated, 7 and 5 for Compiled then Full, 6 and 5 for Full repeated, 5 and 5 for Full then Compiled. Each comparison fixes its own common pool of five slots. Repeated draws of one policy can also complement one another.

These guarantees are conditional on the observed candidates and score ranges. They assess complementarity, not a learned selector or independence from common grader errors.
