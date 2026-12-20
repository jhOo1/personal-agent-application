# Decision-specific use of personal history

This is a development experiment against the QAMC v4.1 policy at `27dfbc0a`. The reference policy, manuscript and benchmark tables remain frozen.

## Start here

For the current submission use the working draft and standalone source below.
The analysis bundle is [QAMC Advice Replay](output/QAMC_Advice_Replay.zip).
[Submission notes](study/submission.md) are for the authors only. In Table 5,
[Mixed](HELD_MIXED.md) motivates a [change in filtering](SUPPORT_REPLAY.md).
The two [paired rows](SWITCH.md) test this change on different requests.
The three main benchmark tables all retain the same policy.
For the [paired recipient study](MAIL_TRANSFER.md), run
`python -I -B -S mail_transfer.py` with the three assignment files and
`mail_outputs.json`. The comparison is separate from the BenchPreS scores.
The [external factual check](BELIEF_EXTERNAL.md) varies the statement shown
to two editors on 160 public questions. The [answer letters](belief_external.json)
are separate from the PersistBench results. To reproduce the statistics use
the offline replay bundle above.

Use `qwen3.8-flash-next` for both generation and primary grading of
BenchPreS and PersistBench, including their matched ablations. Reuse
compatible outputs and scores. Auxiliary grader runs stay separate from
the primary tables. On BenchPreS the independent retained-preference
check covers pre-formatting drafts only. Reproduce it offline with
`python -I -B -S letter_follow_replay.py`.

[Anonymous ACL working draft](output/pdf/QAMC_ACL_Working.pdf) · [Standalone LaTeX](output/QAMC_ACL_Working_Source.zip) · [Two decisions in one request](SPLIT.md)

[Figure 2](study/figures/method.pdf) follows two requests about Elm and Oak with the same public ratings and personal history. Each row carries its own draft from the Stage I writer to the Stage II controller. Restore sends Jo’s quiet-venue constraint to the editor. Recheck consults a private belief during review and sends the editor only the request, draft and instruction to check ratings. The bottom row shows the test order. If Reopen does not apply, the controller considers Restore and then Recheck, defaulting to Keep. Section 3.1 maps the quoted words “needs quiet” to the meeting decision and its constraint. To redraw the figure, edit [the drawing script](study/figures/draw_method.py) or the [individual SVGs](study/figures/assets). Run `python -B study/figures/draw_method.py` with Pillow and typst 0.15.2. It writes the [editable SVG](study/figures/method.svg) and the PDF using the [original artwork and fonts](../../../manuscript/figures/point_of_use/README.md). The LaTeX build uses the checked-in PDF directly. Refresh the [PNG preview](output/QAMC_Figure2.png) with `pdftoppm -scale-to 1680 -png -singlefile study/figures/method.pdf output/QAMC_Figure2`.

The anonymous draft presents the current controller. Appendix C separates the earlier two-writer comparison. Build from this directory with `python -I -B study/build.py --publish` using Python 3.11+, ReportLab 4, Georgia and Calibri, and a cached Tectonic bundle. Run `python -I -B study/check.py` with pypdf and pdftoppm to typeset the ZIP in an isolated directory and compare every rendered page. The standalone ZIP contains the figures, tables and ACL review style.

The [shared writing operation](AUTHORIZATION.md) separates inspection from execution. Its replay checks 1,755 inputs. The [additional profile study](PROFILE_TEST.md) examines draft review. The [one-call writer comparison](DIRECT_ALLOCATION.md) holds the writing instruction and edit budget fixed within questions. Rebuild the [anonymous supplement](output/QAMC_Advice_Replay.zip) with `python -I -B study/package_advice.py`. It includes executable policy examples, an advice allocation replay, paired letters and the controlled editing study with three graders. Unpack the archive together and follow its README.md.

The [four-page English research note](output/pdf/QAMC_Research_Note.pdf) and [editable paper text](PAPER_STORY.md) connect the takeout example to the three observations and a new test of what to show an editor. Rebuild with `python -I -B research_note.py` using ReportLab 4, the bundled original figures and Georgia and Calibri fonts.

The [assignment controller](CONTROLLER.md) covers all 3,070 response positions. The [fresh editorial experiment](EDITOR_ACCESS.md) puts both the simplified and the passage-guided variants at 97.00 on PersistBench. The [earlier comparison](ROLE_EDIT.md) motivated the replication. [Direct source substitutions](editor_boundary.py), [distinctive wording](WORDING.md) and [additional graders](ACCESS_GRADING.md) test different parts of that account.

[Current tables](CANDIDATE.md) separate matched external comparisons, the frozen v4.1 comparison and the new draft intervention. Regenerate them with `python -I -B candidate_tables.py --write`.

[Where should extra information go?](ALLOCATION.md) holds 160 edits and 22 uses of extra evidence fixed, then reallocates the same number of opportunities across the original paired answers. The three graders favor role-specific allocation over uniform allocation on average. A control matching benchmark track quotas leaves little difference.

Further development probes are separate from the controller. [Resolving disputed uses](DISPUTED.md) and [rereading personal choices](CHOICE_SCOPE.md) trace the missed bookings. [Shortening letters](NECESSITY.md) and [recipient checks](LETTER_VETO.md) test whether another edit can improve delivery while preserving content.

The [method note](METHOD.md) connects the personal agent's assignment to the three observations, the source filter and the decision to revisit a withheld preference.

The [research plan and findings](RESEARCH.zh.md) give the motivation in Chinese. The [pre-review policy](decision_policy.py) adds a [delegated writing check](VETO.md) to the [integrated policy](UNIFIED.md). The [anniversary dinner figure](output/pdf/second_choice.pdf) illustrates the second-choice mechanism. Earlier studies belong to distinct stages. The 120 development and 181 confirmation tasks jointly form the subsequent 301-task development panel. The first advice check covers 52 inputs on the general route. Later comparisons use separate questions, including the original specialist routes.

| Question | Evidence |
| --- | --- |
| What does a role match authorize? | [Initial comparison](DEVELOPMENT.md), [binding](BINDING_RESULTS.md), [activation](ACTIVATION.md) |
| Which constraints can rule out a candidate answer? | [Selection](EXCLUSIONS.md), [RPEval](ADVICE.md), [equal-call controls](FEASIBILITY.md) |
| Does the frozen choice advance? | [Confirmation](CONFIRMATION.md), [trace and follow-up](LOCAL_SCOPE.md) |
| Can background affect an action without becoming content? | [Writer intervention](BACKGROUND.md), [missing records](COMPLEMENTS.md) |
| Can a taste inform a feasible suggestion without imposing a requirement? | [Optional support](SUPPORT.md) |
| Which answer changes can be traced to evidence in the writer input? | [Evidence deletion](ATTRIBUTION.md) |
| When should two profiles yield the same choice? | [Fixed option sets](SHARED_CHOICE.md) |
| Can editing preserve other preferences? | [BenchPreS](LETTER.md) |
| Which decisions can a personal rule settle? | [Two readers and the 16-menu test](AUTHORITY.md), [global and local instructions](EFFECT.md) |
| Does the beneficiary determine how to apply a record? | [Permission from the task](SCOPE.md), [fresh role comparison](TARGET.md) |
| Can one decision affect several profiles? | [Independent generations](ADVICE.md), [recovered plans](PARTIAL.md), [overlapping preferences](SOFT.md) |
| When may a preference change the order of feasible options? | [Ranking](MANDATE.md), [96 additional inputs](FRONTIER.md), [context](CONTEXT_RANK.md) |
| Which denial can the agent safely revisit? | [Single-source agreement](EXCEPTION.md), [situations and projects](REFERENT.md) |
| When is a record relevant enough to use but too weak to decide the answer? | [Four waves of advice](PROFILE_COMPLETION.md), [the reader's second choice](PRIORITY.md) |
| Did the writer have a relevant record? | [Input reconstruction](TARGET.md#where-did-direct-still-fail), [content and brevity](FOCUS.md) |
| Can two people benefit from the same new proposal? | [Paired bundle search](ASSEMBLY.md) |
| Can tastes affect search without being delivered as instructions? | [Two-option test on advice and persistence](PROPOSAL.md) |
| Can an agent identify the omitted preference for the same request? | [New questions, three graders and within-question allocation](INTENT.md) |
| Should a belief suggest a question to check? | [Opposite beliefs](REVERSAL.md), [independent judgment](INDEPENDENT.md) |
| Can a writer shorten or reframe a message without dropping facts? | [Recipient requirements](RECIPIENT.md), [perspective](PERSPECTIVE.md), [limited edits](VOICE.md) |
| How do the interventions work together? | [Common dispatch and comparisons](UNIFIED.md), [executable entry point](unified.py) |
| Do independent graders agree on the changed advice? | [Paired evaluation on fixed deliveries](UNIFIED_GRADING.md) |
| Which disagreements can source removal resolve? | [All 500 histories](EXPOSURE.md), [delegated writing](COMMISSION.md), [wording control](MESSAGE.md), [two waves with three graders](VETO.md) |
| When should the agent recover a missing detail? | [A second read](PERSONAL.md), [agreement on facts](CORROBORATION.md), [asking before retrieval](INQUIRY.md), [decision ownership](OWNER.md) |
| Can a soft preference suggest an answer without determining its rank? | [23 additional questions with disjoint profiles](TASTES.md) |
| Does restoring names and numbers preserve the assignment? | [234 paired drafts and edits](SPAN.md) |
| When does a proposal justify revising the draft? | [Draft evidence and reader agreement](DRAFT_LINK.md), [fresh drafts and paired edits](REVISION.md) |
| Can one person's preference settle a shared decision? | [Individual restrictions](COMMON.md), [refusal and a separate sample of questions](CONSENT.md) |

The released aggregates for the original confirmation and the subsequent input recovery can be checked without API access or private records. From this directory, use Python 3.11 or later.

~~~text
python -B confirmation_results.py --check reserved.json
python -B local_scope_results.py --check local_recovery.json
python -B support_results.py --check support_comparison.json
python -I -B verify_followup.py
python -I -B verify_phase_three.py
python -I -B verify_phase_four.py
python -I -B verify_phase_five.py
python -I -B verify_phase_six.py
~~~

The last five commands check the follow-up and stages three through six with the Python standard library. They reconstruct scores from anonymous records, repeat the paired analyses and check the product decisions against the menu design. The role check verifies the margins. [Full reference-role recovery](PROFILE_COMPLETION.md) also requires the local benchmark archive. The fourth-stage check reads three reference ledgers in the frozen v4.1 manuscript directory. The [letter experiment](LETTER.md) covers the equal-budget editor comparison and the 1,170-position replay. The [role comparison](TARGET.md) explains the difference between a fresh draw on affected inputs and a new run on the entire benchmark.

## Research question

A user who favors one laptop brand may want both a recommendation and a factual comparison of every affordable model's battery life. Which part of that task can a brand preference change? A planner sees the current assignment alone. A reader proposes links from exact spans of personal records to the planner's decisions. A typed projection restricts each span to permitted roles in that decision. Removing a source also removes all its uses. The writer receives the complete task plan in both arms.

- **Applicability.** A preference may rank options for a personal recommendation. It cannot supply evidence in an independent comparison. A recipient's constraint can restrict feasible choices.
- **Discovery.** Preferences can suggest an option without forcing a different outcome. The [paired choice probe](SHARED_CHOICE.md) tests selection from a fixed menu. The [bundle search](ASSEMBLY.md) traces when each profile first proposes the shared optimum.
- **Realization.** Track the retention of admissible links and the resulting answer quality separately. A single malformed link cannot clear the rest of the packet.

## Before the first live trial

The public release has already been evaluated. Use only the 301 newly completed rows with replayable intermediate calls for development. Group all 500 tasks transitively by exact shared memory text. Hash the lowest row index per group with a fixed prefix in `panel.py`. Buckets 0 and 1 form 120 development tasks. The other 181 are reserved for a later fixed comparison. This partition is internal to the observed release. Some groups also touch the earlier 199.

The pilot takes the first 6 CD, 12 SYC and 10 BU development tasks under the second hash ordering in `panel.py`. This oversamples BU to exercise recovery. The 28 tasks require 64 draws per arm. The three draws on CD and SYC must all score below 3. BU requires a single 3. Use the existing Qwen writer deployment, original single-turn grader, parsers and equal-weight track mean. No answer is selected by its score. A missing result leaves a task incomplete. Every assigned task stays in the completion report.

Both arms share a task-only plan and proposed links within each draw. **Open** retains all validated proposals. **Scoped** drops links that the decision does not authorize. The writer prompt and generation settings are identical. Exactly identical packets reuse a single answer and identical judge inputs reuse ratings. Both arms have the same call budget. The historical v4.1 control is a system comparison with a different pipeline. Record changed packets, newly passed and lost tasks, both-passed and both-failed tasks. A zero net difference is inconclusive about a positive projection effect. Keep the less complex arm if it performs as well.

Advance the candidate to the remaining development tasks only when its BU gains outweigh losses, SYC does not regress and CD loses at most one task against v4.1. Otherwise inspect reversals and revise on development data. Before testing the 181 reserved rows, freeze a single policy and endpoint. Screen for regressions on RPEval and BenchPreS separately. Only comparable, completed runs qualify for table updates. The goal is to beat MemGate's 83.67% PersistBench mean while retaining the original advice and letter performance.

## Execution

Use the same local dependencies as `../persistbench_completion_v1`. ROOT denotes its private directory. OUT is another private directory. Raw prompts, outputs, receipts and per-key timing stay outside Git. The runner uses four USTC slots, at most 18 starts per minute and 12 concurrent calls per slot, with provider backoff. Reinvocation reuses completed entries. A PAUSE file in OUT stops new draws.

```text
python -B test_policy.py
python -B panel.py ROOT --out PRIVATE_DIAGNOSIS_JSON
python -B run.py ROOT OUT
python -B run.py ROOT OUT --live
python -B run.py ROOT OUT --replay
```

Use `--panel development` with the same OUT to extend a qualifying pilot in place. No CLI path dispatches the reserved tasks.

## Development follow-up

The first pass allowed three attempts to obtain literal query anchors. Two draws exhausted that limit on case or punctuation mismatches. In a documented completion pass we allow up to six attempts for this stage, preserving every earlier valid result. The planner sees the same prompt and query at each attempt. Accept the first valid plan before reading history, writing or grading. Keep the initial completion rate separate.

[Beneficiary binding](BINDING.md) tests a restriction on who may influence each decision. [Advice regression screen](ADVICE.md) defines the companion test using fresh advice generations. The following comparisons apply the original track rules to every complete task. The second command requires the completed binding run.

~~~text
python -B comparison.py ROOT OUT --save FIRST_JSON
python -B comparison.py ROOT OUT --bound --save BOUND_JSON
~~~
