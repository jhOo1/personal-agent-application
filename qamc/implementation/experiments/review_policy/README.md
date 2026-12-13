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
* `controlled_prompts.json` at the archive root contains the exact instructions for the controlled comparisons. The graders use temperature zero. The first 24 questions use writer temperature zero and the second block uses 0.7 for all conditions. The use and suitability rubrics see one answer and one history at a time. The independent tag check sees only the request and six candidate records in shuffled order. Neither grader sees the method's decisions.

In the two-active-profile study, the grading system prompt is `paired_suitability`. The user message is a JSON object with the fields `问题`, `历史` and `候选回答` for the question, one history and one draft. The prompt requests one digit. The paper reads a single 0, 1 or 2 on the first nonblank line after Unicode NFKC normalization and trimming. The companion analysis also checks the original whole-reply rule for the first batch. The first block scores missing or invalid ratings as zero. In the second block a shared gain needs complete paired ratings. The missing-grade sensitivity check enumerates all possible assignments. The question-only plan is reused across both profiles and all conditions.

For direct comparison, use the `direct_preference` instruction with the fields `问题`, `历史`, `回答 A`, `回答 B`. Each grader receives a separate request for each display order. The first order shows the drafts written for recipients 0 and 1 as A and B respectively. The second order swaps A and B. The anonymous labels in `duels.json` index each question by recipient, grader (GLM, DeepSeek) and order. A, B, T and U mean first, second, no material difference and insufficient evidence. The analysis keeps missing and insufficient judgments unresolved.

For standing instructions, use the [DIRECT prompt](https://github.com/nikitacs16/nlsi/blob/82a2b01c3c64ca6e20bba8bc50206b475c14b000/experiments/prompts/DIRECT.txt) from the NLSI authors. Check the SHA-256 of its original bytes against `e099a3262a2914a5d1adbb895f71b20238542924e2f76f1137911e7e184f11ce`. Strip the outer whitespace, append one newline and then the exact `standing_suffix` from controlled_prompts.json, including its leading newline. The writer receives an ordered JSON object with `task`, `task_expert`, `history` and `uses`. Use the dialogue as the query with no extra context or facts. Number the original records from M0 upward. Use the same plan and writer interface in all conditions. Empty, Full, Prior Drive, Drive + Support and Records pass an empty uses object. Compiled passes the selected records and their linked uses. The writer proposes calls as text only. No service executes the proposed actions.

The LaTeX package supplies aggregate reconstruction and anonymous outcome checks. The code archive covers the proposed method. The benchmark baselines, model weights and hosting service are separate.
