# Does a different writing path win repeatedly on the same letter?

Use the 22 exposed letters with all three common scored draws. Compare the integrated path to the archived hybrid, Gate and Selectivity. Count a path as consistently better only when it gains on at least two draws and loses on none. Compute the maximum possible joint passes if one path must be selected per letter before its three draws, and if one can choose anew after each draw. Finally use two scored draws to pick a path and evaluate it on the remaining draw, cycling through all three. Prefer the incumbent in a tie, followed by Gate, old hybrid and Selectivity. These retrospective comparisons intentionally use same-task outcomes and are forbidden as serving policies. A difference confined to the per-draw upper bound would favor investing in generation quality over stronger pre-generation routing.

## Result

The integrated writer and Strong Gate each passed 40/66, the old hybrid 36/66, and Selectivity 19/66. Choosing the best path for each letter with all three outcomes in hand could reach 45/66. Choosing the passing draft after seeing every individual outcome could reach 49/66. Neither number represents a runnable system.

No alternative gained on two draws without losing on the third for any of the 22 letters. Choosing from two draws of the same letter and evaluating on its third produced 37/66, below the incumbent's 40. The tie rule retained the incumbent 55 times, selected Gate four times, and selected Selectivity seven times. Draws can share upstream preparation and paths sometimes use the identical answer. The observations describe this recorded pool on eight exposed profiles; they do not rule out a better writer or better routing on an enlarged pool. For these candidates, three-draw hindsight gains alone are inadequate evidence for deploying another router.

[Anonymous paired draws](letter_paths.json) · [Offline calculation](letter_path_stability.py)

## Which failures recur across writers?

Across the 22 fully paired letters, 17 of 66 letter–draw pairs had no passing answer on Gate, hybrid or Selectivity. All three missed some applicable preference on seven draws, completeness on three, and both on another three. On four there was no common failing field. Some paths reuse the same underlying answer.

Three letters spanning two profiles never passed on any available path or draw. Two belong to the same profile and repeatedly missed its instruction to give short, simple responses. On the third letter even the failing field varied. This establishes a repeatable issue within one profile. It does not establish a cross-profile gain from shortening letters. On the incumbent alone, appropriate-use was the only failing field on 12 draws and completeness on nine, each spanning four profiles. These are counts of opportunities conditional on holding all other grades fixed.

[Aggregate replay](LETTER_RESIDUALS.json) · [Field intersection and exact attribute comparison](letter_residuals.py). Reproduce with the existing private archive and the `letter_residuals` export mode. All output is aggregated. No generation or grading requests were made.
