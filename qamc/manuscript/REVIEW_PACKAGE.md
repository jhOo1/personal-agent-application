# ACL 2027 review package

Checked against the conference and ARR guidance on December 8, 2026. The final eligible ARR submission date for ACL 2027 long papers is January 4, 2027 at 23:59 AoE, or January 5 at 19:59 in Shanghai. The venue commitment date is March 15, 2027. Submission, designated-reviewer registration and venue commitment are separate. [ACL 2027 main call](https://2027.aclweb.org/calls/main/) · [ARR schedule](https://aclrollingreview.org/dates)

## Files

| File | Use in review |
| --- | --- |
| [submission.pdf](submission.pdf) | Anonymized long-paper draft, with the required limitations section immediately after the conclusion and a two-column appendix |
| [submission-source.zip](submission-source.zip) | Rebuilds the manuscript with the official ACL style and BibTeX files; vector sources are included |
| [companion/qamc-companion.zip](companion/qamc-companion.zip) | Optional anonymized material for arithmetic replay and synthetic inference checks |
| [companion/ARTIFACTS.md](companion/ARTIFACTS.md) | Pinned upstream releases, grading distinctions, access and reproduction scope |

In a fresh directory, the anonymous source and evidence archives have no repository-owner handle, local username path or common credential strings in their member contents. The PDF author metadata is blank. The paper text should be understandable without opening the supplementary archives. Raw benchmark histories and prompts, original answers, free-text reviewer outputs and credentials stay in the restricted experiment archive. [Submission checklist](https://aclrollingreview.org/authorchecklist)

## Responsible NLP form draft

Use the live form for the submitting cycle. This evidence map does not assume a completed author declaration. [ARR Responsible NLP guidance](https://aclrollingreview.org/responsibleNLPresearch/)

| Topic | Evidence or answer to carry into the form |
| --- | --- |
| Limitations and risks | Sections 4–5, Limitations and Ethical Considerations. The proposal can prevent an inappropriate disclosure or accidentally omit a needed restriction. Different model graders and older versus final candidate versions remain separate. |
| Artifact sources and reuse | Related Work and Setup reference RPEval, BenchPreS and PersistBench. The artifact note pins releases and records licensing status. The pinned PersistBench license remains unverified; the review package excludes its raw task and answer data. Distribution terms for the new package should be approved by the authors before submission. |
| Data statistics and coverage | Section 4.1 and table denominators cover 151 RPEval, 31 BenchPreS and 34 PersistBench main development assignments, additional exposed controls and the separate 88-task single-preference assessment of the earlier policy. These cohorts are not combined into one evaluation population. |
| Experiments and resources | Report the served model aliases, available upstream Judge identity, exact inference settings, matched draws and request and token costs. The API does not expose hardware consumption or a parameter count for every served configuration. Per-comparison usage is archived. The complete exploratory research budget has not been reconciled. |
| Cleaning and privacy | No raw histories, full letters, private paths or model credentials in the review bundles. Anonymous exports contain counts and positions aggregated from known benchmark records. They are accompanied by a scope statement and are not deployment safety claims. |
| Human participants | The work evaluates existing benchmark artifacts. Auxiliary scoring, masked reading and the recent retrospective role coding do not constitute human evaluation. Do not enter recruitment, payment, consent or ethics-review assertions for new participants without author verification. |
| AI assistance | Hosted models generated and scored outputs and assisted with coding, research analysis and manuscript preparation. The authors should review the final manuscript, analysis and attribution before attesting to AI use in the form. |

## Author decisions still required

- Confirm author order, affiliations, OpenReview profiles and ORCID records. Select the designated contributor and confirm their eligibility.
- Review the disclosure on any publicly identifiable project materials, approval of artifact distribution, and the Responsible NLP form. Review all result claims against the final frozen evidence package.
- Check the live ARR venue and form before uploading. This working archive has no submitted OpenReview manuscript or ACL commitment.

Sources for author actions appear in the [ARR author guidance](https://aclrollingreview.org/authors) and [ARR schedule](https://aclrollingreview.org/dates).
