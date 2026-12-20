# Runtime forensics

This workflow diagnoses a live process. Do not make a fix unless asked.

1. Capture a concrete signal on the affected surface: profile, heap snapshot, trace, or other relevant runtime artifact.
2. Reduce the artifact to a specific hot path, retention chain, repeated work, or blocking reason. Keep the large raw artifact separate from the concise finding.
3. Test the suspected mechanism with targeted instrumentation on the running process when feasible. Distinguish direct evidence from inference.
4. Map the finding to a source file, symbol, and relevant line. If mapping is unavailable, say so.
5. Report the captured signal, reduced finding, confirmation method, source location, and artifact path. Hand off a confirmed cause for a fix or performance change.
