# Trace forensics

This workflow analyzes an existing capture. Do not rerun it or change code unless asked.

1. Identify the artifact format and use an appropriate parser. For large captures, reduce the data to a queryable summary before interpreting it.
2. Find the dominant frames or call path. For leaks, follow references from the retained object to a root. For blocked processes, identify the thread and wait reason.
3. Map the finding to source using the capture's symbols. Resolve missing symbols or state that the artifact cannot support source attribution.
4. Compare a paired capture when available. Without one, report a supported hypothesis rather than a confirmed cause.
5. Return the artifact format and location, finding, source mapping, and confidence. Route a known cause to a fix or performance workflow.
