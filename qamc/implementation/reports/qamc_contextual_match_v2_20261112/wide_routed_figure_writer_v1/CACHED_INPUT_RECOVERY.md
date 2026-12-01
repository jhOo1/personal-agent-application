# Resume an archival input hit

At the start of development wave 07 the frozen control hashes matched earlier requests that had been reused from a different task record. The upstream fresh-only manifest contained neither wire for that task. The local join exited before any new wave-07 dispatch. Waves 01–06 and the archive waves remain settled.

Use `resume.sh development-07` and the same entry point for later waves if needed. It reconstructs only the missing control inputs in memory, from the upstream archive index and its exact visible ledger record. The original frozen selection, writer, score frames and baseline manifests stay intact. The adapter verifies both the stored service identity and the request hash. The frozen runner then rechecks both control hashes before constructing the derived wire. Its existing global cache includes the derived writer and both grades.

A crash or cache lookup failure is not permission to resample. Keep the same wave identity and inspect its settlement before dispatch. The private run log retains the original lookup error.
