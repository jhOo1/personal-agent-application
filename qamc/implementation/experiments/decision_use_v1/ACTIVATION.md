# A match opens the task. A use still needs a compatible decision.

A question about where to live can make access to biking trails decisive. Finding a record about biking confirms a personal decision. It gives the agent a reason to check complementary constraints on the move, including work connectivity and the partner's commute. Asking the planner to anticipate every relevant aspect separately risks missing those constraints.

## Candidate from the development comparison

Given the task alone, list the aspects that can depend on a particular person. Independently plan the requested decisions. If there is an open aspect, propose record spans and allowable operations as in Scoped. Check whether any compatible span matches an open aspect for a legitimate beneficiary. A positive match activates the Scoped packet, including its complementary typed links. A negative match sends only the task and decision list. Independent decisions receive no attached evidence in either case. A shared writer still sees the rest of the packet.

This candidate makes two changes relative to the strict Bound procedure. It lifts a single accepted link to a task-level activation and accepts unambiguous pair objects or a single pair of indices in the matcher output. The same integer, range and type checks still apply. The original gate ablation shows the effect of the first change alone. The language model supplies the judgment about the beneficiary. Code enforces the source, decision and role references.

## Verification

The candidate on the 120 development tasks is a replay against the cached calls. It uses no outcomes for routing. Each activation choice is computed from the task and reader outputs. Each resulting packet and answer must hash to an observed packet and answer. Only then does the script join ratings. A fresh deployment can skip the record reader when there are no open aspects. The projected writer inputs are identical on replay.

For the 52-request RPEval development screen, check that both whole-task matches and position matches at least equal the fresh v4.1 control, with no increase in mean underuse or overall severity. Use the same public route predicate and leave correspondence, reusable and specialist flows intact. If the screen fails, refine on development data. Do not use the reserved 181 cases to choose between policies. Keep new results separate from the published 500-task ledger.

~~~text
python -B activation.py ROOT OUT --save activation.json
python -B advice_roles.py OUT ASSETS --save advice_roles.json
python -B activation.py ROOT OUT --advice-assets ASSETS --save advice_activation.json
~~~
