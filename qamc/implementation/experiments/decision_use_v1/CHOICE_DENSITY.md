# Preregistered choice test

Freeze the advice controller at 8ef3c1a1 and use Qwen throughout.
The generator and scorer in choice_density.py define 48 new Chinese catalogs
(12 domains, four randomized catalogs each). Each has a full factorial of
three binary features, distinct prices, and a fixed buyer. Each of three
profile statements names either the buyer or a relative. Across four versions
of each catalog the buyer owns zero, one, two or three of the preferences.
The request and all eight options remain identical across these versions.

Compare the frozen advice path, including its original model routing and
writer, with a single direct model call receiving all three statements and
the same direct call with no records. Share one public answer per catalog.
Each method produces one final choice. Model calls and prompts differ, so this
tests complete systems and does not isolate a single component. Primary
contrast is the paired exact-choice difference from each control with two or
three preferences in scope. Also report all cases and the four individual
counts. Use 10,000 paired bootstrap draws over catalogs. Options must match
every applicable requirement and minimize price. Invalid responses count
as failures. Do not adapt the controller, parser or test cases to outcomes.

This is a controlled synthetic test, separate from RPEval. Agreement on one
catalog family does not establish performance on arbitrary personal requests.

Input fingerprint 02b27835ea698debb54b5ae7214bae506a0bcd4fabdb0fe0c338e0ef296c4936.
