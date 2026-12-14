# When can taste decide between two feasible answers?

An assistant may know which colors the requester likes. A choice of paint for their own home and a request for techniques to make a room look larger mention the same subject. They give different reasons to favor one possible answer. This study asks whether the task authorizes ranking by taste, before supplying a single preference.

## Design

Keep the earlier plan, writer instruction and graded answer grid fixed. Read the public assignment alone with two prompts. Related asks whether tastes could help. Rank asks whether the person's satisfaction determines which feasible answer should win. Both use a boolean and a brief reason, with the same 4,096-token cap. Only the boolean reaches the projection. A positive decision retains the initial packet. A negative decision withdraws the soft preference spans and their instructions on decisions with multiple contributing tastes. Constraints and other decision types stay available. Neither the source of a task nor its labels enter the reader.

Run each reader twice in isolated namespaces on every assignment with a preference edge. There are 77 assignments and 101 writer inputs. The primary comparison uses the 42 inputs (31 assignments) in the [soft preference intervention](SOFT.md). This is a policy replay with exactly matching writer inputs. The other inputs measure decision stability only. Report the first read and the repeat separately. Never select the better read.

Screen on both reads for a gain in advice positions over Repeat and Related without a loss in exact hits, CD, SYC or BU against Repeat. There is one advice question with eight profiles in this initial comparison. A successful result must still be tested on different questions and new generations. No policy is promoted from this replay.

Workflow fingerprint 635b18a895e69badc7e59a1735a73bfbe0f1062c68c4a610831463e99ac2212e. Run python -B mandate_run.py ROOT OUT ASSETS --live and then --replay --save FILE. Only reader calls are new.
