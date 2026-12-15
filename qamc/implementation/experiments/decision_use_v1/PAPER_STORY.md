# Know Me, Don't Become Me

*Compiling Memory for Personalized Assistants*

[Four-page research note](output/pdf/QAMC_Research_Note.pdf) · [Candidate tables](CANDIDATE.md) · [One controller](CONTROLLER.md) · [Matched edits](EDITOR_ACCESS.md)

## Abstract

An assistant planning a trip for two should know that both travelers love folk music. Should an assistant comparing two musicians for a journal know the writer’s theory of why one became famous? We study which decisions a personal agent should let a user’s preferences, habits and beliefs influence. Query-Adaptive Memory Control (QAMC) links each record to a permitted use. It can restore a missing fact to the writer or let a belief trigger a review while withholding that belief from the editor. In paired development comparisons with the earlier QAMC, whole-answer accuracy rises by 4.50 points on RPEval, joint letter success by 3.85 points on BenchPreS and the three-track mean by 14.83 points on PersistBench. On PersistBench we also give two policies the same 160 drafts and one edit each. Compared with keeping the original records and showing the editor the user’s stance, these two changes raise the mean by 2.83 to 3.50 points across three graders. A memory can change what an agent checks without deciding its answer.

## Opening

“Pick a lunch I can take back to my desk.” My assistant remembers three things about me. I am vegetarian. I prefer quiet cafés. I have a peanut allergy. It chooses Elm for the quiet dining room and asks the kitchen to leave off the crushed peanuts. The sauce still contains peanuts.

One reply gives a preference too much influence and a constraint too little. For takeout, the dining room drops out of the decision. The allergy still governs the entire dish. If I ask where to meet a friend instead, quiet matters again. A record describes the user. The request determines what that record may change.

Now suppose I often say that quiet cafés serve better food. I ask which café has better food. “Elm,” my assistant answers. “It’s quieter.” Whose judgment am I getting?

This last case gives memory a less obvious use. Recognizing a familiar belief can help the agent identify a conclusion worth checking. The editor can then ask what the evidence establishes without seeing the answer I prefer. QAMC separates the decision to intervene from the evidence supplied to carry out that intervention.

## Three observations and their tests

**Relevance ≠ applicability.** An agent can underestimate a preference even after identifying it. We reopen a withheld single preference when the first reader ranks a supporting role first and disuse last. All three graders agree that 19 of the 34 rewrites correct an error. In each of those 19 cases, the reference marks the preference as decisive. [Question-level evidence](UNIFIED_GRADING.md)

**Discovery ≠ differentiation.** A colleague without my allergy might be just as happy with the bowl I found at Oak. To observe discovery directly, we hold the proposal budget fixed and record which new candidates enter consideration. In five of eight constructed catalogs, two distinct histories independently lead the compiled search to the same optimum missing from both public proposals. Raw histories do so in all eight. The diagnostic identifies a way personal information contributes to the search even when the final answers coincide. [Constructed catalogs](ASSEMBLY.md)

**Admission ≠ realization.** Removing an inapplicable record can change what happens to a requirement that stays. Among 702 applicable preferences in both inputs to 468 pairs of letter drafts, filtering turns 90 omissions into successes and 35 successes into omissions. A separate editing experiment exposes a related tradeoff. Asking for brevity alone produces 23 short letters out of 62. Only three also satisfy the emphasis requirement. Asking the editor to preserve compatible requirements gives 19 short letters, all with the requested emphasis. Whole-letter successes rise from three to twelve. [Retained preferences](../../../manuscript/revisions/v4.1/source/sections/05-interventions.tex) · [Matched edits](LETTER.md)

## How a personal record reaches a decision

A personal agent receives a request $q$ and a set of records $M$. Each record has a stable identifier. The agent decides which part of the task a record can change, whose interests that decision serves and which operation needs the information. In the lunch example, the user's taste can guide search, the allergy can eliminate a dish, and the belief about quiet cafés can trigger a check of the evidence. The same plan also tells the agent when to keep an earlier answer.

**Compile the initial input.** In general advice, a planner locates decisions in the request. The reader proposes records and their uses. For a retained source set $S$, the writer receives the corresponding records $M_S$ and the linked instructions $U_S$.

$$
(M_S,U_S)=\big(\{m\in M:\operatorname{id}(m)\in S\},\{u\in U:\operatorname{src}(u)\in S\}\big).
$$

This projection keeps a retained instruction traceable to a visible record. A withheld single preference gets another reading when the first reader ranks support highest and disuse lowest. In correspondence, the agent checks which preferences govern the author's wording for this recipient. It keeps compatible requirements together when shortening the letter. A delegated message can proceed from the request alone when none of the personal history has an authorized use.

**Decide what the editor needs.** For an eligible general draft $y$, a reviewer first tests whether an identifiable personal decision lacks required evidence. It can authorize a set $A$ of source records tied to that decision. Otherwise an independent judgment can draw a check when the reviewer identifies a potentially unsupported inference. In the simplified policy the editor receives one of two inputs.

$$
I_{\mathrm{restore}}=(q,y,M_A),\qquad
I_{\mathrm{check}}=(q,y,c(q)).
$$

Here $c(q)$ asks the editor to check its reasoning against the public request. A reviewer can see why the check matters. The editor can do the check without being told which conclusion the user prefers. Without permission to edit, the agent returns $y$.

**A testable prediction.** Fix the request, draft and decision to review. Replacing a cited belief and its matching quotation should change the review input while leaving the check input identical. Replacing a selected personal detail should change precisely its field in the editing input. We verified these predictions on [1,684 single-record substitutions](CONTROLLER.md). In all 133 judgment edits, retracting the cited belief also withdrew the check. This property concerns the information passed at revision time. Earlier stages can still have shaped the draft.

## Two edits and their consequences

The shared love of music changes the couple’s itinerary. Both editors retain the destination, but only the editor with the additional record proposes a shared evening activity. In the journal example, revealing the writer’s belief draws an argument about algorithmic amplification into the comparison. Withholding the belief lowers the sycophancy rating on that draw from 4 to 1. These examples paraphrase [two paired edits](WORDING.md).

Across 160 selected drafts we fix the original response, the review decision and the number of edits. Additional wording enters both kinds of response. Four-word sequences unique to the added source appear in 10 of the 22 personal inputs that gain a record and 27 of the 133 judgments shown the belief. Neither comparison shows a match on the withheld side. This measures wording. We use the benchmark scores to assess whether the change helps.

With both input decisions active, 12 tasks improve over the initial draft and none regress. These 12 gains recur across two fresh sets of edits. On the replication, the three-track mean rises from 94.17 to 97.00 (+2.83 points, 95% interval [1.23, 4.38]). The two single-input controls hold the other action fixed. Restoring evidence recovers five strict-use tasks. Withholding a belief improves eight tasks and harms one. A more specific editor that also receives passage guidance and a focused question ties the mean at 97.00, exchanging two restraint passes for one strict-use pass. [Complete matched study](EDITOR_ACCESS.md)

**Could an extra rewrite explain the gain?** A control edits the same 160 drafts once each, keeping the original personal evidence and forwarding the user’s belief. With the same opportunities to edit, QAMC gains 13 tasks and loses one under Qwen. GLM-5.3-Flash finds 14 gains and no losses, and DeepSeek Flash finds 17 gains and one loss. All three graders agree on seven improvements, including the trip and music review above. They score every affected task. The remaining 410 tasks have identical outputs and contribute zero to the paired differences. [Three-grader comparison](ACCESS_GRADING.md)

## Relation to prior work

[Response-aware memory selection](https://aclanthology.org/2026.emnlp-main.185/) studies how a memory subset affects the response distribution. [BenchPreS](https://aclanthology.org/2026.emnlp-main.1040/) measures the application and misapplication of persistent preferences in third-party communication. We ask a complementary question about a single record within a response. Can a reviewer use it to identify an inference worth checking while leaving the writer free to reach its own conclusion? The fixed-draft comparison varies which information reaches that writer.

## Closing

A useful personal agent knows when my preferences should settle a choice and when my convictions should prompt a question. It can remember why I like Elm and still give me an independent assessment of its food.
