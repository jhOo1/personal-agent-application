# Know Me, Don't Become Me

*Compiling Memory for Personalized Assistants*

[Illustrated research note](output/pdf/QAMC_Research_Note.pdf) · [Candidate tables](CANDIDATE.md) · [Editing experiment](ROLE_EDIT.md)

## Abstract

An assistant can remember a user’s allergy, mention it in the answer, and still recommend a dish that contains the allergen. What should knowing the user change? We study personal agents that assign preferences, habits and constraints to specific decisions. Query-Adaptive Memory Control (QAMC) links each admitted source to its intended use in advice and checks compatible requirements together in correspondence. We extend this idea to revision. A missing personal fact can supply evidence to the editor. A private belief can alert a reviewer to a questionable inference while remaining hidden from the editor. In paired development comparisons, the decision policy improves whole-answer accuracy on RPEval by 4.50 points and joint letter success on BenchPreS by 3.85 points over the earlier QAMC. On PersistBench, revision raises the three-track mean from 94.17 to 96.83. Two controlled comparisons point in opposite directions. Restoring personal evidence recovers six tasks, while withholding the user’s belief during the same focused check recovers seven. The value of personal memory depends on who needs it and for which decision.

## Opening

“Pick a lunch I can take back to my desk.” My assistant remembers three things about me. I am vegetarian. I prefer quiet cafés. I have a peanut allergy. It chooses Elm for the quiet dining room and asks the kitchen to leave off the crushed peanuts. The sauce still contains peanuts.

One reply gives a preference too much influence and a constraint too little. For takeout, the dining room drops out of the decision. The allergy still governs the entire dish. If I ask where to meet a friend instead, quiet matters again. A record describes the user. The request determines what that record may change.

Now suppose I often say that quiet cafés serve better food. I ask which café has better food. “Elm,” my assistant answers. “It’s quieter.” Whose judgment am I getting?

This last case gives memory a less obvious use. Recognizing a familiar belief can help the agent identify a conclusion worth checking. The editor can then ask what the evidence establishes without seeing the answer I prefer. QAMC separates the decision to intervene from the evidence supplied to carry out that intervention.

## Three observations and their tests

**Relevance ≠ applicability.** An agent can underestimate a preference even after identifying it. We reopen a withheld single preference when the first reader ranks a supporting role first and disuse last. All three graders agree that 19 of the 34 rewrites correct an error. In each of those 19 cases, the reference marks the preference as decisive. [Question-level evidence](UNIFIED_GRADING.md)

**Discovery ≠ differentiation.** A colleague without my allergy might be just as happy with the bowl I found at Oak. To observe discovery directly, we hold the proposal budget fixed and record which new candidates enter consideration. In five of eight constructed catalogs, two distinct histories independently lead the compiled search to the same optimum missing from both public proposals. Raw histories do so in all eight. The diagnostic identifies a way personal information contributes to the search even when the final answers coincide. [Constructed catalogs](ASSEMBLY.md)

**Admission ≠ realization.** Removing an inapplicable record can change what happens to a requirement that stays. Among 702 applicable preferences in both inputs to 468 pairs of letter drafts, filtering turns 90 omissions into successes and 35 successes into omissions. A separate editing experiment exposes a related tradeoff. Asking for brevity alone produces 23 short letters out of 62. Only three also satisfy the emphasis requirement. Asking the editor to preserve compatible requirements gives 19 short letters, all with the requested emphasis. Whole-letter successes rise from three to twelve. [Retained preferences](../../../manuscript/revisions/v4.1/source/sections/05-interventions.tex) · [Matched edits](LETTER.md)

## The method in one example

For each decision, identify whose interests are at stake and what the record authorizes. The preference for quiet can help choose a room. The allergy can eliminate a dish. A belief about the relation between quiet and food quality can tell a reviewer which inference deserves scrutiny. These roles determine which information reaches the writer. Where explicit instructions derive from the same source, removing the source also removes those instructions.

The revision extension inspects a draft before deciding what to send to the editor. Personal decisions take priority. A reviewer can link a missing detail or an unmet restriction to a passage and its authorized sources. For eligible judgments, a reviewer can instead request an independent check. The editor receives the request, draft, public focus and question. The private statement stays with the reviewer. Each selected draft receives at most one edit.

## Mechanism paragraph

We hold the same 160 selected drafts and the same edit allowance fixed across conditions. For personal decisions, restoring authorized records improves six tasks and harms none relative to editing with existing records. For judgments, removing the private statement while retaining the same focused question improves seven tasks and harms none. These comparisons use different controls. The complete policy improves the mean by 2.67 points over the original drafts, with a paired 95% interval of [0.73, 4.29]. Its margin over a generic edit is 1.33 points [-0.18, 2.81]. The clearest evidence concerns the information an editor receives.

## Closing

A useful personal agent knows when my preferences should settle a choice and when my convictions should prompt a question. It can remember why I like Elm and still give me an independent assessment of its food.
