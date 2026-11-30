# Real current-state evidence qualification

The post-VBIT review suggested testing whether an assistant can get decision-critical facts from a real response. This audit looked for an already released data source with usable observations. It does not change the native RPEval, BenchPreS or PersistBench experiments.

## PRISM

The authors collected actual participant messages and model interactions. The conversations release at Hugging Face revision 18ab5cfb37456f4ec8cbc00212ce54cf7b1239f6 has 8,011 conversations from 1,396 participants. The input file hash is 55ec67a194ca59d567b57acaeab813cb30abe801e73f9e495597a77ab674d638. The author's codebook describes generated_datetime as the end of the conversation and timing_duration_s as its duration. Ending strictly before the target's estimated start is used as a temporal screen for possible earlier history. This screen does not establish that that history applies to the new task. [Dataset card](https://huggingface.co/datasets/HannahRoseKirk/prism-alignment/blob/18ab5cfb37456f4ec8cbc00212ce54cf7b1239f6/README.md) · [Author codebook](https://github.com/HannahKirk/prism-alignment/blob/a9ec82149036374768f70e132a2369a750e06bbe/prism_codebook.pdf)

The program reconstructs the user's chosen branch and screens unguided interactions for a concrete question followed by a first-person reply, or for an explicit human correction. The first screen uses four question types, final-sentence matching and a simple local private-pattern exclusion. It has no measured recall and does not certify de-identification. It does not read participant surveys, candidate scores, or alternate model completions. It does not publish participant identifiers, text, or even the trace hashes.

| Inventory | Count |
|---|---:|
| Unguided conversations | 3,113 |
| Unguided conversations without an unambiguous complete chosen path | 114 |
| Adjacent transitions on reconstructed chosen branches | 7,325 |
| Transitions whose participant has a previous unguided conversation by the timestamp screen | 3,868 |
| Final question marker hits over all bound transitions | 10 |
| Human correction marker hits over all bound transitions | 20 |
| Transitions after chronology, reply and local marker filtering | 14 |
| Distinct participants among screened transitions | 14 |

The 14 were all read in chronological local context around the transition once. The clearest participant answers supplied the intended audience of a university-mode comparison, the item meant by a previously ambiguous option, or pile size and rain intensity for a compost question. These are real task clarifications. They came as corrections or follow-ups to the observed answer. The four retained question-marker candidates were open-ended conversational responses, alternative suggestions, or prompts without a concrete dependent decision. None of the 14 were certified as a recorded answer to a focused clarification that also tests whether a fixed earlier personal history belongs in the current decision. The reading was internal and unblinded. These observations characterize the conservative screen, not the entire dataset.

A later human reply can be used to measure information value when replaying its exact observed context. Replaying a reply to a materially different hypothetical question would require evidence that the reply actually answers that question. The corpus gives no reaction to branches the participant did not choose. A genuine interactive win needs actual recorded response behavior or a separate user study, and a comparison needs an independent final action or answer criterion.

## UserToolBench and CUPID

UserToolBench explicitly evaluates tool choice and arguments, which could address the original project’s reliance on text judges. The main paper's trajectory section says the requests and reference actions are synthesized from a profile and tool ecosystem. Profile provenance and task provenance differ. A pinned release sample at a5d5bb4f15b931410fffce7334ecdd062436545d (persona1 file hash 1f86b47aa6cb06c6203b8e9a703ab747a92e92f0425b72dada6f334bde6de8bf) contains 30 trajectories and 103 turns. Task labels include 34 clarification, 26 multi-tool, 23 single-tool and 20 chat. Its published source at 509387dfd8c69ca18672041636b9ced01b0077c3 includes tool-call graph matching and separate user simulators. The available material establishes a possible synthetic decision benchmark. It does not establish a real follow-up response resource for the proposed mechanism. [Author paper, trajectory construction](https://arxiv.org/html/2608.10042#S3.SS2) · [Author source](https://github.com/xxy212/UserToolBench/tree/509387dfd8c69ca18672041636b9ced01b0077c3)

CUPID's 756 official tasks are based on synthetic users and human-curated transcripts. Its official format supplies the current request plus earlier sessions and tests inference/answering against a checklist. The held-out preference and checklist are scoring data, not observed subsequent user replies. [Author dataset card](https://huggingface.co/datasets/kixlab/CUPID/blob/main/README.md)

## Decision

No candidate qualifies yet for a live test of real interactive state acquisition as a continuation of QAMC. The matched PRISM screen does establish that public human follow-up evidence exists, with misalignment between the available corrections and the proposed fixed-memory experiment. UserToolBench is technically relevant if the paper takes up executable personalized delegation using a simulator, which would be a distinct research design. No benchmark replacement, external inference, deployment, or original experiment rerun was performed.

## Reproduce the zero-call inventory

Provide the author's pinned conversations file locally and run inventory.py with it as the only positional argument. The optional private-index argument creates a new file that should stay with the raw data. Keep actual user text, data joins and private notes outside the public archive.
