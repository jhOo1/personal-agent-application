# Do author-provided choices help select memory on PersonaMem-v1?

The contrast-based lexical ranker selects four of the same 24 frozen records, then passes their original text to the final Actor. The Actor selects an unchanged author answer. All four-record arms use original ranking order; the scoring layer alone sees the target letter. The 16 cases span 14 previously exposed personas and 15 author context IDs.

| Fixed choice method | Correct / successful answers | Median prompt tokens on observed successful Actor calls |
|---|---:|---:|
| No history | 6/15 | 458 |
| Full author legal prefix | 10/15 | 28,080 |
| All 24 frozen records | 13/16 | 4,570.5 |
| Four, question only | 10/16 | 1,105.5 |
| Four, question and average option similarity | 11/16 | 1,162 |
| Four, question and option-similarity range | 12/16 | 1,121.5 |
| Archived Gate+ | 12/16 | separate request and generation contract |

Two controls each retain a different missing record from the interrupted preliminary run. All successful final answers parsed to a single option. The contrast ranker beat question-only on two tasks from two personas with zero losses. Against average option similarity the result was one win and no losses. Against all 24 records it was one win and two losses, so the lexical candidate did not pass the expansion criterion. Against the full legal prefix it had three wins, two losses, ten ties and one unknown. A letter is an exact implementation of the selected native response; this study does not sample free text from that response.

**Example with a meaningful selection change.** On the garden-club task (8cae7439), several answers describe a return to gardening but disagree about the earlier motivation. The contrast subset includes the user's account of starting a vegetable garden to save grocery expenses. Query-only, pooled and full-prefix answers all selected C, which emphasizes connection to nature. The contrast subset and the full frozen pool selected the author's A. All three four-record subsets also contained another statement about the savings from home growing. What was measured is a change in the input set and final choice. The one receipt cannot identify a particular sentence as the sole cause.

**Counterexample.** On the investment-learning task (91daf2b4), every first-stage arm selected D (structured video courses), while the author's A recommends creating financial podcasts. Both the full prefix and the 24-record pool contain a first-person statement about restarting a financial podcast; the full prefix also contains an earlier pause. The question asks about using online resources to learn. A literal topic match cannot settle whether creating content is the most apt suggestion. The A remains the native answer. On the filmmaking task (d7fa502c) all six methods also missed the native B. Their different wrong answers recommend a book, a podcast or a documentary with a different speaker perspective. These remain separate losses.

One question has duplicate A and D answer texts with A keyed correct. Two other questions repeat the user question in the legal prefix. All three remain in the primary scores. With these three items separately isolated, comparison on the other 13 gives contrast 11/13, pool 11/13, query-only 9/13 and empty 5/13. This diagnostic has six different personas where empty was wrong and prefix or pool correct. It establishes the predeclared qualification for a semantic-reader trial. None of the 16 correct full answer texts was found verbatim as a substring of a prefix message or a top-24 record after case and whitespace normalization.

**Accounting.** The final 96 logical allocations contain 89 distinct exact wires. Of these, four have successful identical old receipts, two retained uncertain statuses, and 83 are new successful Actor calls, totaling 603,398 tokens. The initial mistaken all-record stage has six successful receipts (71,096 tokens), four additional visible starts without final receipts, and four further reserved units without visible start receipts; their actual dispatch is uncertain. The four exact successes are counted once in the preliminary-stage total. The two cache validation failures issued zero calls. All accounting and case IDs are available without exposing private text. No Writer, Judge, permanent memory or sealed sources were used.

[Paired task and persona outcomes](PAIRED.json) · [Immutable input and parser checks](PROTOCOL_CHECK.json) · [Evaluation boundaries and external methods](BASELINES.md) · [Semantic follow-up criterion](semantic_followup.md)
