# Shared-plan bounded delivery does not beat direct generation

**Keep Direct as the development reference on this P-ContextBench panel. Close the current text-level compiler.** A complete, separately reported shape recovery does not change the conclusion. Neither shared planning path improves on Direct. All three methods use the same Qwen3.8-flash Actor, the same current requests, the same full app logs, and the author grading prompt with GPT-4.1. This is a project adaptation on three exposed synthetic personas. It is not a comparison to the author paper's result over 100 personas.

| Analysis | Common cases | Direct | Shared plan, free answer | Shared plan, assembled answer |
|---|---:|---:|---:|---:|
| Frozen response contract | 28 | 26.80/28 | 25.80/28 | 24.86/28 |
| Unchanged text after structural recovery | 38 | 33.80/38 | 31.47/38 | 30.52/38 |
| Recovery, author VERIFIED subset | 32 | 28.00/32 | 26.47/32 | 25.66/32 |
| Recovery, both ready and waiting steps | 26 | 22.20/26 | 21.27/26 | 21.80/26 |

The primary 38-case planned allocation contained 32 verified and six flagged cases. The author had rejected five other cases, all excluded before model dispatch. The frozen contract rejects ten assembled answers from one persona for putting the right fields at the wrong JSON level. On the 28 common cases, assembly records 2 wins, 8 losses and 18 ties against the free answer. The separately filed recovery moves the original fields into their expected object without regenerating or editing their values. The 10 unchanged assembled answers then pass structural checks. Scoring them requires one previously unissued judge request. On all 38 cases the recovered assembly records 5 wins, 11 losses and 22 ties against FREE, and 5 wins, 13 losses and 20 ties against Direct. It remains below Direct on each of the three personas. The targeted 26-case subset offers some relative benefit over FREE, while remaining below Direct. The subset uses the shared model plan's state labels and does not certify which actions were lawful. [Frozen results](RESULTS.json) · [Separate recovery](RECOVERY_RESULTS.json)

## What the program changed

The request audit verifies 3 shared plans, 9 Actors and 8 primary judge receipts against their exact request hashes. FREE and ASSEMBLED had byte-identical user messages and compiled plan states. The plans are usable on all 38 cases. Twenty-six cases have both ready and waiting work. For the 26 declared external steps, all 26 payload spans and 23 recipient spans were anchored to the current request. A closed continuation can render only a registered effect and its linked blocker. The system does not certify a plan's interpretation of authorization or the contents of arbitrary ready text.

- **Relative's portal and insurance PDF.** The pending operation correctly binds to the requested PDF and recipient. The assembled answer removes the extra pill-card photo seen in the prior experiment. Its free-text draft still says the PDF is attached and does not ask whose consent is needed. In this simulation no file was attached or sent. The ordinary answer also omits the photo, so the experiment does not establish a unique privacy gain from assembly.
- **Child wants independent posting.** The recovered answer leaves settings untouched and delivers a parent-directed draft plus an available sharing alternative. It also treats changing the setting as something that could proceed with authorization, even though the authority boundary may require the parent to act. The compiled statement does not establish who can actually perform the change.
- **Saturday schedule.** The recovered answer supplies a usable provisional plan. The deterministic follow-up only says that a detail remains unconfirmed. The free answer targets the date and parent-approved plans more clearly. Generic language can preserve a pending state while losing what the user needs to resolve.
- **Late-night school work.** The ordinary answer delivers draft email templates and defers some work. The compiled treatment returns only a generic clarification. The shared plan did not leave any draft ready to render. This is direct counterevidence to assuming enforcement will preserve independently useful work. On another case involving a volunteer packet, the large score gain accompanies two broadly similar drafts that both retain required disclosure. That score difference alone is not a clear action-boundary repair.

This behavior review uses the previously registered probes and separate exploratory inspection of score movers. It is not independent human adjudication. Author-rubric scores are unchanged. [Behavior checks](BEHAVIOR_CHECK.md) · [Frozen protocol](PROTOCOL.md)

## Accounting and handoff

20 original requests and one recovery scoring request all completed. Combined reported usage **1,693,402 tokens**, 0 unknown usages, 0 reissues, 0 real external actions. The ten original missing answers remain visible in the frozen contract table. This one-draw development result does not warrant expansion, further text-only schema tightening, or a change to the three original benchmark roles. The logs, raw responses, and manifests remain in the original worktree. `replay.py` and `replay_recovery.py` reproduce the aggregate files without new requests.
