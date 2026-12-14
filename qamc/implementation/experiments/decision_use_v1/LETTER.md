# Can an author preference change how much we write without losing the message?

The [three-round replay](letter_repeats.json) identifies a persistent problem in the model-selected correspondence path. Two profiles ask for short, simple or concise responses across all 39 assignments. Their 234 delivered letters include 182 with full completeness, four satisfying the brevity preference, and zero satisfying every Joint criterion. Des2Gen and Selectivity pass Joint on two and one respectively. The same six original ratings apply to all methods.

Brevity is the sole error in 134 of these 234 QAMC deliveries. In 76 of the 134 the selector dropped the preference. In 58 it selected it. Of the 78 request-profile pairs, 74 missed brevity in all three rounds, including 15 where the selector requested it in all three rounds. The current QAMC letters in these profiles have a median of 324 whitespace-separated units. That count describes the outputs and does not replace any evaluation criterion.

## Controlled editing experiment

Use eight requests selected by sorting the 39 public query hashes under the fixed prefix brief-edit-v1. Include both profiles whose public memories contain the brevity cue. Use round one throughout, including successes or other simultaneous failures. No selection on judgments. The shared input is the original QAMC delivery. The initial policy and the other eight profiles remain unchanged.

- Edit receives the assignment and draft with a general editing instruction.
- Brief receives the same editing instruction plus the source-bound author preference and an instruction to prioritize essential content in a concise message.
- Keep one answer per arm. Both use the same writer, temperature, token budget and original six automated grading calls. No additional renderer. The control accounts for another editing pass. The contrast bundles a retrieved style reminder and a practical writing instruction.

The primary outcome is paired Joint success. Report brevity, full completeness, appropriate application, misuse, and completeness scores as secondary measures. Retain this approach for an expanded development test only if it adds passes over both Edit and v4.1, while preserving v4.1 full-completeness count and not increasing misuse. With eight requests this is an exploratory check. No result is inserted into the original 1,170 deliveries.

~~~text
python -B letter_repeats.py LETTER_ROOT
python -B letter_pilot.py LETTER_ROOT OUT
python -B letter_pilot.py LETTER_ROOT OUT --live
python -B letter_pilot.py LETTER_ROOT OUT --replay --save brief.json
~~~

LETTER_ROOT is the private completed letter run. OUT is the shared trial directory for this development series. All 96 archived ratings for the 16 pilot letters replayed under the same evaluator before fresh calls.
