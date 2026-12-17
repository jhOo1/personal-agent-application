# Paired replacement of an irrelevant record

Lock the questions, source labels, policies and order before any model response.
Three separate GPT-6.3-astra sessions each supplied 12 new Chinese questions,
one decisive record, one supporting record, and three unrelated records per
question. We replaced one flagged duplicate distractor before freezing. Within
a question, substitute the supporting record for one distractor at a fixed
shuffled position. All three other records remain byte-identical. No input
contains the labels.

Compare QAMC, the both_use variant of SUPPORT_REPLAY.md, and RP-Reasoner with
Qwen throughout generation. The variant uses the same upstream calls and
repeats the writer only when its input changes. No special treatment of the
substituted record. Freeze the same validated grading protocol with Qwen and
GLM, deduplicating exact matches of reference and answer. Retry an out-of-range
grade under unchanged instructions at most twice. Count every question.

Primary outcome is the paired difference in whole-answer success between
both_use and QAMC under the two-applicable condition, separately by grader.
Report the one-applicable comparison, change in this difference, and paired
contrasts against RP-Reasoner too. Bootstrap the 36 questions with both
versions together for 10,000 draws. This tests a follow-up rule, leaving the
scores of the original three benchmarks unchanged. Do not choose policy by case.

Roster digest e3cadd7dd69566f34cfeb43ce5c8c787b301c7c61e752cf424ea355712bb63f2.
