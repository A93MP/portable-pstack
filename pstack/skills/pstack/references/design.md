# Design and implementation

## architect

Map constraints, existing boundaries, data ownership, and likely change paths before proposing architecture. Compare the smallest viable options against correctness, operational cost, and future change. State tradeoffs and the evidence behind the recommendation. Keep the design proportional to the problem.

## statechart

Use this workflow to model a transition system in TLA+ or inspect a Lean 4 proof, then render the result as Mermaid. For TLA+, encode agreed rules as invariants, list named actions in `Next`, and check the model with TLC. Include an explicit terminal no-op when deadlock checking would otherwise treat a valid end state as a failure. Replay any modeled bug path against the real implementation one action at a time.

For Lean, inspect one named theorem and its supporting lemmas. Report unproven steps, open goals, unsafe native evaluation, and custom axioms. A chart explains a proof but does not replace a build or axiom check. Keep models and generated output in a scratch directory. Report the exact command, model scope, omissions, and verdict. Never weaken a rule just to make the model pass.

## make-bot-ui

Use when a user wants a clickable local page to trigger an authenticated webhook. Keep the credential on a local server. The browser sends a small JSON object to that server, which forwards it to the webhook. Treat incoming payloads as untrusted, use the same named fields at both ends, set a bounded timeout, and avoid retries unless the operation is idempotent. Never print or log credentials.

Before saying the page works, send one harmless payload and check the response. If failed requests must survive, append them to a local queue and drain it from the receiver rather than relying on frequent polling. Bind beyond loopback only when remote access is required. Check the existing network setup and give the user reachable URLs. Do not install software, expose a service, create credentials, or change network access without authorization.

## typescript-best-practices

For TypeScript changes, apply principle-type-system-discipline first. Model variants with literal discriminants, validate external data once, and keep it `unknown` until parsed. Prefer schema-derived types, `satisfies`, and exhaustive `never` checks. Avoid casts and optional-field bags. Use object arguments unless argument overhead matters on a hot path. Test real framework behavior when practical and use structured diagnostics instead of shipped console output.

## correct

Use this when the same repository mistake recurs or the operator corrects an agent. Read recent commits, reversions, review notes, instructions, and workaround comments. Group mistakes into classes and act on classes seen at least twice. Prevent each mistake at the highest effective level: architecture and ownership first, then types, lint or CI checks, behavior tests, and prose only for judgment calls.

Fix the frequent classes in separate commits. Prove each new check fails on an actual past mistake, and run the same check locally and in CI. Put exceptions beside the violation with a reason, expiry, and human approval. Maintain a table mapping rules to enforcement and remove rules once the mistake is impossible. Report each class, evidence, chosen enforcement, and why a stronger level did not fit.

## sharpen

Make the task deeper without making it broader. Before rewriting the request, name what a top professional would add, the raw source material to inspect, the specific methods and tools to use, and what independent evidence would establish correctness. Rewrite the request to ask for that work. Ask the agent to prototype choices that experiments can settle and recommend from observed results. Leave preference choices that experiments cannot settle to the user.

## reframe

Teach the expert terms for the thing the user is building, using their files, code, and description as the starting point. If the description could mean several problems, list two or three candidate problems, the term for each, and a distinguishing signal. Rank 8 to 12 useful terms by how much they change the design. For each, explain it plainly, connect it to the user's description, link a real project or paper that uses it that way, and say what request the term enables.

Name two or three neighboring fields, what transfers, where each analogy fails, what is missing from the user's description, then rewrite the description using the terms. Open every source and confirm its usage. Remove unconfirmed citations.

## arena

Use parallel candidate designs when one attempt could lock in a poor shape. Open a phase checklist. Give every candidate the same artifact request and a rubric of three to six concrete criteria. Use separate output locations and authorized workers. If a candidate returns no artifact, continue with the remaining candidates and record the dropout.

Read every candidate fully and score criterion by criterion. Pick the base that is easiest to maintain without breaking invariants. Walk each losing candidate once and graft only its strongest useful ideas. If the candidates converge, record the consensus. If they diverge sharply, improve the task framing and rerun. Verify the synthesized artifact. Report the base, rationale, grafts, rejected ideas, dropouts, and verification evidence. Do not initiate delegation without authorization.

