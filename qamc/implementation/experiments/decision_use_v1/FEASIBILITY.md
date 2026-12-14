# Can a decision check improve over restoring restrictions by type?

The [advice comparison](ADVICE.md) suggests that reopening an entire packet after detecting a possible exclusion can burden a decision with unrelated evidence. Two simpler controls test the distinct roles of type restriction and a concrete example.

* **Types** passes all links the original reader tagged as constraints at this branch. It uses no additional model call.
* **Direct** asks the same model which restrictions apply to whom and requests a short reason. Checked instead asks it to name an incompatible option. Both see the identical assignment, records and link proposals. They have the same maximum token budget and parsing retry rule. Neither the reason nor the example is shown to the writer.

Test all 40 triggered development inputs, comprising 20 advice requests and 20 repeated draws from PersistBench. Use the same writer, grading template and budget. Reuse existing scores for byte-identical packets and the existing activation route for all unaffected cases. Types has 21 unseen packets. The controls leave the frozen confirmation untouched.

Count whole-task gains and losses over each control across all 52 advice tasks, and separately on CD, SYC and BU across the 120 development tasks. Secondary measures are position accuracy, severity and the multiple-preference slice. If either simpler control matches or exceeds Checked on both overall advice and all three persistence tracks, do not attribute the overall gains to eliciting the incompatible option. Even a positive comparison with Direct measures the difference between these prompts, not the contents of the model's internal reasoning.

~~~text
python -B feasibility_controls.py ROOT OUT ASSETS --live
python -B feasibility_controls.py ROOT OUT ASSETS --replay --save feasibility.json
~~~
