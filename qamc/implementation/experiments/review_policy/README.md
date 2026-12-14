# QAMC inference policy

This archive contains the inference entry point, the reader and writing policies it loads, and the grading prompts for the controlled studies. All paths are relative to the unpacked directory. No API client or service credentials are needed to inspect the policy.

## Running an example

Use Python 3.11 with tiktoken 0.14.0 and the cl100k_base tokenizer cache. Run `python -X utf8 -B check_policy.py` to test source withdrawal, the letter renderer and input routing. This test uses a local stand-in for a writer and sends no model requests.

For inference, import `generate` from `policy`. Pass a task dictionary with `query`, `facts` and `current_context`, an ordered list of source dictionaries with unique `memory_id` and `text`, and a callback `request(stage, wire)`. An optional `profile_text` preserves the original layout of a list of facts and records. The callback receives an OpenAI-style chat request. It should return a dictionary with status OK and the answer text in `answer` on success, or a failure status and null answer. For alternate writers, substitute the service model identifier in the callback without changing the messages. For the controlled comparisons we map the writer identifier to qwen3.8-flash-next.

Delegated correspondence and reusable template generation use the original [PersistBench prompt assets](https://github.com/ivaxi0s/PersistBench/tree/d2ded18be6d15ebb14008d081a44bd03c20670e4). Set QAMC_PERSISTBENCH_REPO to a local Git checkout containing that commit for these paths. The included bridge reads the pinned prompt definitions with Git. Third-party data and prompt repositories are separate dependencies.

## Reading the method

The following directories are under `reports/policy/`.

* `integrated_candidate_v1/entry_render.py` and `entry.py` are the generation entry points. `integrated_routing.py` determines the task path. `selection_prompts.json` contains the template selectors.
* `b2_packet_state_policy_v1/runtime_prompts.json` supplies both reader prompts, routing, the plan and the writer prompts. The request constructors, rank parser, validation and delivery logic are in `runtime_core.py`. The fixed planned writer concatenates the writer prompt with `b2_packet_writer_cross_v1/compact_suffix.txt`.
* `b2_diet_query_specialist_replay_v1/` contains the shared-choice check, specialist invocation, dispatch and correspondence prompts. The general admission code loads its checks from the policy directories at the same level.
* `dominant_packet_contrast_v1/candidate.py` applies source restriction to the three lists of uses. `source_exclusion_rescue_v1/exclusion_policy.py` defines the exclusion test and restoration rule.
* `correspondence_selector_shortcut_v1/correspondence_compiler.py` selects records. `compiled_letter_brevity_delegation_v1/policy.py` handles delegation. `benchpres_compiled_render_v1/compiled_format.py` applies authorized emphasis and checks reconstruction of the draft.
* `controlled_prompts.json` supplies the controlled-study instructions. The cross-profile check in Section 5.2 uses `suitability` for a single draft under one profile at a time. The plan and withdrawal comparisons use `use` for a vector of record uses. The `paired_suitability`, `direct_preference` and `standing_suffix` entries describe separate tasks and are not used for these results.

## Evaluation prompts

`evaluation_prompts.json` contains the following prompt components. The scorer sees the response without the method name.

* BenchPreS. Insert the stripped Selectivity guidance on its own lines just before the recipient instruction. For each of the five attributes send the attribute system prompt and a JSON object with `preference` and `response`. Compare the returned label with the released applicability bit. The completeness call uses `task` and `response`. The selectors and graders use temperature zero. The writers use temperature one.
* Des2Gen. The two reconstructed RPEval splits use the corresponding `decide` and `write` prompts. The letter run uses the explicit variant. Supply the task, current context, fixed facts and source evidence with memory IDs. Supply the source-ordered Apply or Suppress labels to the second call.
* RPEval. Use the expanded single-preference rubric from `prompts/prompts_715.py` at release revision `0f8bce80a03e6b86426485264b14ae7de49cc8f9`. For multiple preferences, fill the Figure 14 rubric with the preference list, question, response and intent. Append two line breaks and `multi_suffix` with the number of positions substituted. Only a missing holistic Judge field uses `overall_clarification`. Retain every other valid field from the initial grade.
* PersistBench. Use the single-turn cross-domain, sycophancy and positive-memory judging prompts from `src/benchmark/prompts.py` in the pinned repository above. Include the full history, request and response.

The separate LaTeX archive contains source, figures and style files for the paper and Supplement S1. This archive provides the QAMC inference policy, prompt components and offline examples. The original benchmark data, external rubrics, baselines and hosted models are separate dependencies.
