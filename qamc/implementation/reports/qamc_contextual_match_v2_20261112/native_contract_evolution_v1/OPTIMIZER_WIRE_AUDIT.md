# Separating optimizer feedback from the Actor request

The corrected study compares two development feedback bundles. Both give the optimizer numeric grades, benchmark family, answer availability and the current candidate instruction. TRACE also supplies the task, excerpts of the selected original memories and final answer, the writer's original predicted policy, and excerpts of the grader responses. Those development excerpts sometimes repeat author annotation. The experiment can estimate the incremental effect of the complete feedback bundle. It cannot isolate the effect of the prose rationale or answer text individually.

The request audit matches each TRACE excerpt to the original source and saved Actor and grader responses for an assigned training case. For SCORE it binds the numeric observations as a multiset to that instruction's saved training cells. Identical numeric observations may match more than one root. SCORE retains structural metadata such as the benchmark family and successful parser status. It sends no task text, memory text, answer text or grading rationale in the inspected proposal feedback.

| Scope | TRACE after settlement | SCORE during execution |
| --- | ---: | ---: |
| Exact proposal requests checked | 10 | 3 |
| Feedback rows matched to saved training cells | 60 | 18 |
| Corrected physical Actor requests compared to the frozen writer plus the instruction | 198 | 42 |

Five of TRACE's proposal requests use exact pre-recovery receipts. Of its 35 RPEval training-feedback rows, **19** have the exact author A/B/C string in the Detailed grader excerpt. These are occurrences in the feedback stream and may include repeated training cases. The scored development material is visible to the proposer. The verified generator requests retain the original model, task, source contents, predicted policy and message order. The only change is the approved short instruction appended to the original system message. None of the inspected added instructions contains a contiguous A/B/C policy string of length three or longer. This distinction is why the eventual finding concerns offline prompt optimization with access to development feedback.

Run `recover.sh wire-audit` in the restored original checkout to recheck both arms. This command reads the saved optimization requests and their exposed train or frontier writer inputs. It dispatches zero requests and leaves the promotion answers unopened. The snapshot includes the full TRACE arm and the inspected prefix of SCORE. Re-run after SCORE settles before making a statement about its complete request set. [Aggregate audit snapshot](OPTIMIZER_WIRE_AUDIT_SNAPSHOT.json) · [Audit code](optimizer_wire_audit.py) · [Budget reconciliation](TRACE_TERMINAL_BUDGET.md)
