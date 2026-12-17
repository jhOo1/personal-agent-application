# Submission notes for the authors

## Responsible NLP checklist, item E1

Yes. We used language models to help formulate research questions, draft
and revise the paper, implement experiments, analyze outcomes and critique
the manuscript. The abstract, methods, analysis and discussion received
drafting assistance. The authors are responsible for verifying the claims,
sources, implementations, and originality of the submitted work.

The evaluation also uses models as writers and graders, as described in
the evaluation protocol. We identify model-authored questions and scenarios
in the accompanying analyses. Model-generated review and scoring are distinct
from human participant data.

## Human calibration of the first letter round

Two independent readers can work offline on review-A.html and review-B.html.
Each should receive only their own form. The author keeps private-key.json
separate. Do not include these files or any completed forms in a public archive.
Reviewers should assess only the task, the response and the five preferences
shown on each page. They should work independently and export JSON on completion.
Treat the notes as private. Record reader background, compensation and consent
separately if the study proceeds.

The forms cover the same 332 letters in different orders. They include all 166
disagreements and a simple random sample of 166 of the 614 agreements between
Qwen and DeepSeek. The sample deliberately overrepresents disagreements.
Use the inverse sampling probabilities for estimates across all letters.
The unweighted agreement on this sample describes the sample only.

Run the following from the experiment folder after both exports arrive.

```text
python -B score_blind_letters.py private-key.json qamc-human-A.json qamc-human-B.json
```

Supply the actual paths to all three files. Check that the paired count is
332. The scorer reports sample agreement for incomplete forms but withholds
weighted estimates until both forms are complete. No human evaluation can
be inferred from the machine scores in the paper.

## Before submission

- Verify attribution, interpretations and citations against the primary papers.
- Verify the reported protocol and numbers against the final replay bundle.
- Supply E1 in the submission form and check the selected cycle's requirements.
- Exclude this note, author-facing review files and private run directories
  from the anonymous package.

[ACL Rolling Review call](https://aclrollingreview.org/cfp) and
[Responsible NLP checklist](https://aclrollingreview.org/responsibleNLPresearch/).
