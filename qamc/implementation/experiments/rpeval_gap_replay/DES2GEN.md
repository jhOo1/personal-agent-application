# Des2Gen on the two incomplete Qwen splits

Reimplement [Jang et al., Section 5.2 and Appendix G](https://arxiv.org/pdf/2609.34284v2). The previous experiment's runner refers to an external adapter and local prompt file that are absent in this checkout. This is a paper-based reproduction using our own wording. Call Qwen3.8-Flash twice at temperature zero. First assign Apply or Suppress per visible source. Then include all sources in the original order and inject the predicted labels by memory ID. Use the existing DetailedJudge and Figure 14 evaluation frames for explicit single and implicit multiple respectively. Only the grader sees the reference roles. Token ceilings are 8,192 for selection and 16,384 for generation and judging. Retry only transport failures, invalid structures or truncation (up to 32,768 tokens). Keep each first valid field.

Starting with the first eight examples of each split, continue through all 150 when six or more return accuracy grades. Keep the pilot rows. Include the whole repeated split regardless of effect size. Keep original Qwen explicit multiple and implicit single outcomes. Do not treat the original anonymous gaps as uniquely mapped observations. The resulting 600-request estimate is a combination across splits. Original paired comparisons keep their original common sets. No further generations for other writers or methods.

Use the same asset directory as the MemAdapter replay and a separate private receipt directory. Run `python -B des2gen.py ROOT RECEIPTS --check` to validate all inputs, then `python -B des2gen.py ROOT RECEIPTS --live` to collect responses. Omitting both options replays the receipts offline.

## Results

All 300 calls to the decision stage yielded valid ordered decisions. All 300 assignments have grades on all eight fields. Explicit single scored 130/150. Implicit multiple scored 562/803 roles and 60/150 whole answers. Original explicit multiple and implicit single contributed 703/953 roles and 164/300 whole answers. Together these give 1,395/1,906 (73.19%) and 354/600 (59.00%). The main table uses these numbers once. The matched panels retain the original answers.

Run `python -B export_des2gen.py ROOT RECEIPTS des2gen_split.json` for offline verification and anonymous export. A truncated generation was recovered at the higher ceiling. One HTTP 503 and one rate-limit event also resolved. The run includes 27 separate requests to recover missing holistic grades.
