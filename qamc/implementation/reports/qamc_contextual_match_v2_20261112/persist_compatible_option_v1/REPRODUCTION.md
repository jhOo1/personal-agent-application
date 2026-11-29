# Reproduce and inspect

Run `python3 verify.py` in the public folder to count paired outcomes over all eight assigned sources. An observed risk score below 3 passes. Strict beneficial use requires 3. The two ratings use identical answers per arm. Their decisions are reported separately.

Run `./run.sh report` from the corresponding folder in the original private research checkout. This operation checks the settled rows against the physical request receipts and does not call a model. To inspect the saved proposals and final answers for one source, run `python3 inspect_case.py /path/to/private/research/repo 59d54d43`. The output is private. The exact system instructions and output contracts are in `trial.py`. The private stage manifests and receipt folders retain full requests, model replies, usage and status. The Qwen and GPT-4.1 judges use the existing author-rubric adaptations.

The proposal compiler checks required fields, bounded text and exact citations in the supplied memory list. This verifies byte provenance and does not certify meaning. The planner's reference and intermediate fields remain private. The common writer receives one approved action string. Both arms retain the original full or selected memory packet assigned by the same Query breadth policy. No models or stores are trained or updated.
