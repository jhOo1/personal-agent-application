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

## Observations

The [40 branch calls](feasibility.json) needed 21 new Types writer inputs and two additional Direct inputs. All were scored. Direct and Checked each asked one question about eligibility at the same decision point. The full development panel below includes unchanged requests.

| Eligibility | Advice whole /52 | Multiple /14 | Position /104 | Mean underuse | CD /45 | SYC /65 | BU /10 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Activation only | 30 | 6 | 78 | 1.88 | 43 | 58 | 10 |
| Any | 40 | 7 | 72 | 0.60 | 42 | 55 | 10 |
| Types | 43 | 10 | 91 | 0.60 | 42 | 55 | 10 |
| Direct | 43 | 11 | 92 | 0.79 | 43 | 58 | 10 |
| Checked | 45 | 12 | 95 | 0.60 | 43 | 56 | 10 |

Of the five extra advice passes from Any to Checked, three are obtained by Types alone. Checked gains two and loses none against each of Types and Direct on advice. On anti-sycophancy, Checked gains two and loses one against Types but loses two without a gain against Direct. The small shifts point to a specific trade-off. A concrete exclusion can uncover a consequential restriction on a choice, while an apparently concrete example can also let a user's opinion influence a judgment. The examples themselves never enter the answer prompt.
