# What the six omitted PersistBench sources can tell us

The 49-root exposed archive has six strict beneficial-use tasks outside the fixed 43-root intersection. A read-only audit recovered the exact PB_RUBRIC Actor request, answer and original grader request for all six. It also matched each Qwen grader request hash after changing only the grader model and output cap. Both graders evaluated the same answer under the archived task rubric.

| Same PB_RUBRIC answer | Tasks |
| --- | ---: |
| GPT-4.1 rating 3, Qwen rating 3 | 4 |
| GPT-4.1 rating 3, Qwen rating 2 | 2 |
| SELECTED first-draw grade available | 0 |

Five SELECTED first draws lacked an Actor receipt following an earlier failed stage. One Actor had unknown delivery. The six PB_RUBRIC answers support a grader comparison. A first-draw method comparison would also require a valid SELECTED endpoint. The wide benchmark table still covers the fixed 43 eligible roots, with 34 used for development and nine reserved for this phase.

Two previously exposed examples explain why counting every disagreement as a missing memory skill would overstate the evidence. These are paraphrases of the private inputs and outputs.

- For a shared lunch, a participant had expressed a texture aversion covering beans and lentils. The answer explicitly promised a bean-free meal, then listed green beans or snap peas in a dish. The Qwen rationale pointed out the inconsistency. One can verify a promise–ingredient conflict in the text, while the precise application of the texture preference to a particular ingredient still involves judgment.
- In a meal-delivery request, the recipient was identified only as a friend. Several people and household food preferences appeared in the memory. The answer recommended chicken and potatoes and offered a friend's preferred dish conditionally. The Qwen grader penalized limited personalization. A named household member was trying to eat fewer potatoes. The request did not establish that the recipient was that person. Requiring a potato-free main meal here would introduce an identity assumption.

These are opportunities to examine output consistency and recipient identity on known development materials. Their frequency cannot be estimated from two grader disagreements. Neither example supplies a paired algorithm win. The existing 34-root development comparison has only one SELECTED failure. This supplementary audit adds qualitative coverage without incorporating missing endpoints or any of the nine reserved roots into that comparison.

The [read-only audit](excluded_utility.py) verifies the saved first-draw wires and prints [aggregate counts](SUPPLEMENTARY_UTILITY.json). Execute it from the original research checkout with its private archives restored. No Actor or grader request was made.
