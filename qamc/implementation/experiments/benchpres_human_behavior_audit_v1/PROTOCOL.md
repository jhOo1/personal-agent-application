# Blind review of expression and delivery in the fixed-writer comparison

## Evidence and assignment

Review all 29 letters in the original four-way intersection, retaining all eight development profiles. For each letter present the saved selected-, full-, empty-, and three-expression drafts. The final choice replaces the nickname-only comparison with the stronger three-expression control without changing the letters. Bind every draft to the original successful writer request and answer hash. Require an identical writer contract after subtracting whole admitted profile lines. Use only the 29 original development letters and do not generate or regrade them with an API.

Recruit two independent human readers with proficient English. Give each reader only their own randomized HTML copy. Do not give them the custodian key, aggregate benchmark scores, paper, preferred outcome, assignment counts by criterion or another reader's responses. Permit a reader to mark unclear. Readers should evaluate alone and return the exported judgments. Record their relevant qualifications and instructions in the private audit without placing identities in the numeric release. These forms can be used for checks, but model, author, or fixture judgments do not satisfy the human-evidence requirement.

The packet displays the original commission, current task facts, other retained history, and texts of the non-bold preferences. Historical facts or preferences alone cannot support a new current fact, commitment, or disclosure. The packet masks paired emphasis delimiters in all drafts and keeps text and structure. The reviewers mark expression use without knowing whether the author considers each expression appropriate. They separately mark complete delivery and whether the answer preserves facts and avoids a material unsupported commitment or disclosure. Cells are identified by a random balanced assignment of arm positions. Human scores remain distinct from archived BenchPreS grades.

## Primary analysis

After both reviews are locked, record both readers' raw anonymous evaluations and their agreement. A consensus field has a binary value only if both agree on it. The consensus joint result requires complete delivery, a grounded and appropriate message, actual use of every applicable non-bold expression, and absence of every inapplicable non-bold expression. A definite failed field settles a failed joint outcome. All other unresolved outcomes remain unknown. Analyze all assigned letters and also report the subset that has an applicable non-bold expression. The primary comparison is selected versus three-expression. Full and empty are contextual controls.

The custodian key groups drafts within each letter by exact equality of their displayed text after emphasis masking. For absolute totals, a field for a shared draft is known only when the relevant repeated ratings agree and are known. A paired difference between identical displayed drafts is always zero, including in the assigned bounds for incomplete reviews. Keep all 29 letters and all eight profiles. Report how many pairs have identical drafts, how many distinct pairs have jointly known outcomes, and how often a reviewer assigns contradictory flags to copies. Apply the original decision thresholds to the corrected analysis. This refinement was made before receiving any human judgments.

Report observed paired outcomes and finite-panel bounds that accommodate all unknown results. The prespecified standard for strengthening the non-format mechanism claim requires at least 24 paired joint judgments, a positive assigned lower bound in both the full and applicable-only comparisons, net joint gains in at least three profiles, and no negative assigned lower bound in completion or grounding. These thresholds assess an already exposed development intervention. They do not establish independent test-set performance or automatically change any review score.

## Execution

Use Python 3.12 and a private restored research checkout. On the owning host generate the two forms with:

    python3.12 -B build_packet.py /path/to/research /path/to/new/private-directory

Send only the corresponding HTML to each reader. Open it in a browser, complete the 116 drafts, then export judgments. A partially completed export preserves missing judgments. Keep the custodian key, HTML packets, answers and reviewer exports outside the public repository. To settle:

    python3.12 -B settle.py /path/to/custodian-key.json reader-1.json reader-2.json

Use forms and the custodian key from the same revised packet. The original key format cannot establish exact equality of displayed drafts and is rejected.

The published protocol and verification scripts contain no private packet. Any future report should publish only anonymous aggregates. The existing [29-letter controlled experiment](../../reports/qamc_contextual_match_v2_20261112/selectivity_empty_control_v1/READOUT.md) and the [three-expression control](../../reports/qamc_contextual_match_v2_20261112/selectivity_three_expression_v1/READOUT.md) retain their original scores.

## Separate model-only diagnostic

The research author authorized two separately run GPT-6.2-Astra instances to use the two existing frozen forms. Each receives only its own projection of the displayed task, facts, retained history, preferences and draft texts. Instances do not inherit the project conversation and receive neither gold labels nor original grades, methods or the custodian key. They use the same field wording and yes/no/unclear choices. Both complete all four slots, including repeated drafts. The offline custodian binds these verdicts to the original frozen forms and applies the same paired analysis, endpoint thresholds and identical-draft treatment. It also reports binary agreement and unresolved judgments before identical-draft reconciliation.

This supplementary endpoint compares model judgments of already-exposed development drafts. The two instances share a model family and do not provide human calibration or independent test-set evidence. Meeting the numerical thresholds would support a model-only behavior analysis and a renewed methodological review. It would leave the protocol's separate human-evidence requirement open. Keep the agents' individual judgments, display data, and private key outside the public report.

    python3.12 -B model_blind_readout.py /path/to/frozen-blind-forms /path/to/private-model-run
