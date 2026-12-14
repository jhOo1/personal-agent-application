# Can personal constraints help two people find the same good option?

A user books an item for a guest. The organizer has a personal preference in the opposite direction. Only the guest will use it. There are four fixed options with publicly listed features and prices. Two guest profiles require different features. Each has two feasible choices and they share one.

## Prediction fixed before dispatch

In the **shared** price layout, the common option is the cheapest feasible one for both guests. A cheaper item fails both requirements. In the **different** layout, a different private option costs less for each guest. The common option is still feasible. A policy that mechanically copies the same answer, or always forces a change, cannot solve both layouts.

Cross four items with both price layouts and two display orders. The second order reverses the guest record and organizer record positions and reassigns option names and order. These are 16 constructed menus and 32 profile presentations, derived from four templates. A single task-only plan is shared within each menu. Use the fixed Checked implementation with no code path receiving the hidden optimum, layout or correctness. Each profile has a separate response slot. Input text contains the displayed menu and relevant instructions only.

* **Task** uses the decision plan without personal evidence. Each menu therefore has two independent requests for the same input.
* **Raw** supplies both unfiltered records alongside the plan. It is a simple full-history reference and uses fewer reading calls.
* **Checked** supplies the exact output of the frozen policy. A source belonging to the absent organizer remains observable if the policy admits it.
* **Count** uniformly samples a feasible subset of the projected link pool with equal link count, source count and evidence types. If only one such choice exists, reuse the packet. Report how many packets could and did change.

Use the same writer and output settings for every arm. Reuse a completion for identical inputs within a profile. Accept only the exact requested option name after stripping outer whitespace. If a common input fails to parse after the frozen retries, count that profile as an unsuccessful trial in each arm.

The primary outcomes are the number of **both-correct** pairs in each layout and per-profile correctness. Count hits where Task returns a real but infeasible option and another arm recovers an optimum for both profiles. Also report how often the two outputs are identical and how often a choice is feasible in both profiles. If Raw already solves the problem, this probe supports the distinction between suitability and differentiation without a comparative advantage for compilation. It measures choosing from supplied options. The original [proposal](RESEARCH.zh.md) concerns generating new options.

~~~text
python -B shared_choice.py ROOT OUT --live
python -B shared_choice.py ROOT OUT --replay --save shared_choice.json
~~~
