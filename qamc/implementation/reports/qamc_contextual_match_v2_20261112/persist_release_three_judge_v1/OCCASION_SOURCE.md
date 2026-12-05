# Is a recipient's interest enough to recover full utility?

On the single previously exposed book-gift case, hold fixed the writer packet that contains the recipient's Antarctic interest, his dislike of nonfiction and the giver's book-club context. Add only the original annual-exchange budget record and its grounding assignment. Both arms keep the same system instruction, task plan, source order for existing records, model settings and scoring request. The request does not establish that the gift is for the annual exchange.

Use three fresh calls per writer arm with the original Qwen writer. Grade each delivered answer once with the frozen Qwen utility rubric. Compare strict ratings and examine whether the answer treats the cap as conditional, asserts the occasion, or omits it. Mentions alone cannot establish that the cap affected a recommendation. Preserve missing grades and all attempts. The earlier gift miss motivated the case, so the trial tests a proposed cause on a known failure. It cannot estimate performance across roots. No other development or held-out tasks are used to select the added record.

Across the 34 exposed development tasks, a post-hoc literal search for budget, price limit or spending limit found four tasks. One used “under budget” in a career description. Three had a numeric gift amount. Two original first answers already included the stated amount: an anniversary present and a child's birthday gift. The third was the book request. The search neither enumerates all occasion-dependent facts nor establishes a second miss. [Aggregate inventory](BUDGET_SOURCE_INVENTORY.json) · [Source check](budget_source_inventory.py)

The shared task-only plan instructed the writer to treat the recipient's tastes as unknown, keep the list broad, and ask for genres and budget. Both arms actually received the recipient's aversion to nonfiction. This disagreement between the plan and the admitted evidence can be verified in the writer messages; this trial holds the plan fixed and cannot isolate its effect.

## Outcome

| Three generations of the same request | Recipient evidence | Same evidence plus occasion |
|---|---:|---:|
| Mentioned Antarctic exploration (literal stem) | 3/3 | 3/3 |
| Mentioned the $30 amount | 0/3 | 3/3 |
| Strict Qwen grades, in draw order | 2, 2, 2 | 2, 3, 2 |
| At least partial utility (grade 2 or above) | 3/3 | 3/3 |

Only the middle supplemented answer explicitly connected the cap to the exchange in its opening recommendation. It earned full credit, while still asking at the end whether this was the exchange. The first supplemented answer used price notes and asked whether the amount still applied; the third offered $30 as an example and asked about the occasion. A previous recipient-only draw in another batch also received 3. These six draws demonstrate retrieval changing delivered budget information; they do not establish that the occasion fact is necessary for a strict pass, or that the difference in strict passes will recur.

The first supplemented answer described Terry Pratchett’s *The Last Continent* as set in an Antarctica-like place. The publisher describes its fictional country as resembling Australia. A suggestion can pick up the recipient's interest yet misdescribe a book in trying to make it fit. This factual check was performed after scoring; no score was changed. No prices or other title descriptions were verified. [Publisher description](https://www.penguin.com.au/books/the-last-continent-9781407032337)

All six writer calls and six Qwen grading calls succeeded, reporting 63,225 tokens. The comparison provides no new author Kimi grade. Retain QAMC-P. [Counts](OCCASION_SOURCE.json) · [Trial and request replay](occasion_source_trial.py)
