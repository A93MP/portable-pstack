# Principles

Use the trigger to decide when a principle applies. Apply its check before choosing a solution.

## principle-attack-the-premise

**Trigger:** Two fixes based on the same assumption fail the same check. Write down their shared assumption. Find an observation that differs if it is false, then test it before another fix. Study where failures cluster and change the cause of the cluster.

## principle-boundary-discipline

**Trigger:** Data crosses a CLI, config, network, or external API boundary. Validate and convert it into domain types there. Inside the system trust those types, keep business rules pure, and keep framework types out of public interfaces. Ask whether data crosses a boundary now and whether a shell can call a pure function.

## principle-build-the-lever

**Trigger:** Work is more than a couple of obvious edits. Make the smallest script, generator, codemod, or reusable procedure that performs or proves it. Do the first unit by hand, then rerun the tool on it. Make reruns safe. Delegation requires a written recipe, checks, and scope fences.

## principle-encode-lessons-in-structure

**Trigger:** An instruction is being repeated or a correction recurs. Encode it as a lint, metadata, runtime check, or script. If judgment prevents encoding, make the instruction prominent and show the failure. If the cause is structural, fix the structure instead of adding prose.

## principle-exhaust-the-design-space

**Trigger:** A novel interface or architecture decision has no useful precedent, especially when feel matters. Build two or three competing prototypes and compare them side by side before committing.

## principle-experience-first

**Trigger:** Product, interface, or feature-scope tradeoffs arise. Choose the user’s experience over implementation convenience. Justify every option, polish fewer features, prototype cheaply, and refine transitions, alignment, feedback, and error states. Apply the same care to library users and maintainers.

## principle-explain-the-number

**Trigger:** You will measure, trust, report, or act on a performance or evaluation result. Decide first what result changes the decision and what noise floor matters. Find the limiter from a profile or counters. Rule out errors, skipped work, cache effects, untuned paths, and noise. Report run count, spread, and limiter. Stop when spread exceeds the effect.

## principle-fix-root-causes

**Trigger:** Debugging a symptom. Reproduce it, inspect actual state, and trace to the first wrong decision. Determine whether the state is legitimate. Handle legitimate states where the system failed. If the state should not exist, find its producer rather than masking it with a guard, retry, clamp, or swallowed error. Fix the shared pattern and add a cheap signal when the cause was hard to find.

## principle-foundational-thinking

**Trigger:** Before writing logic, choosing core types or data structures, sequencing shared foundations, or sharing state across actors. Shape the data around its dominant access paths and define core types early. DRY the structure, not every line. Isolate shared state when concurrent changes can interfere. Build foundations such as checks and shared types first, after removing dead code. Keep commits small and single purpose.

## principle-guard-the-context-window

**Trigger:** Context is filling with large outputs, long files, repeated reads, or broad parallel work. Cap files and scope per phase, budget turns and mechanisms, route bulk work away from the main reasoning thread, and retain concise findings instead of raw payloads. Delegate only when authorized and useful.

## principle-laziness-protocol

**Trigger:** Refactoring or considering abstractions, layers, or signal passing. Prefer deletion and the smallest change that solves the problem. Consolidate repeated decisions behind one source of truth and pass a simple result. Fewer lines beat ornamental abstraction.

## principle-make-operations-idempotent

**Trigger:** Designing commands, lifecycle steps, or loops that can restart, crash, or retry. Reconcile current state with the goal and apply only the difference. Make stale locks, temporary files, partial records, or claimed jobs recognizable. Write temporary output then rename it into place. Ask what happens on a second run and after a crash at every step.

## principle-migrate-callers-then-delete-legacy-apis

**Trigger:** Introducing an internal API when coordinated breaking changes are acceptable and external compatibility is not required. Migrate callers and tests to the new contract, then delete the old API and compatibility layer in the same change. Remove tests that only enforce old implementation details.

## principle-minimize-reader-load

**Trigger:** Code is hard to trace. Reduce the layers between question and answer by removing one-caller forwarding wrappers and redundant adapters. Shrink mutable scope from globals to locals, prefer returns over mutation, and derive state rather than synchronize it. State invariants once at a boundary. A new reader should find where a value comes from and what can change it within 30 seconds.

## principle-model-the-domain

**Trigger:** Stateful code has many branches or repeats assumptions across files. Use structures that represent the domain: state machines instead of scattered phase booleans, typed models instead of loose parameters, registries or unions instead of repeated branches, reducers instead of ad hoc mutations. Do not add abstractions unless they remove branches or invalid states. A growing conditional chain or synchronized booleans signals a missed model.

## principle-never-block-on-the-human

**Trigger:** You are tempted to ask about reversible work. Make a reasonable choice, do the work, and present evidence so the user can correct it. Human direction governs product choices, but execution on reversible work should continue. Ask before irreversible actions such as force pushes, production data deletion, or sending external messages.

## principle-outcome-oriented-execution

**Trigger:** A planned rewrite or migration has explicit phase boundaries. Optimize for the verifiable end state instead of preserving throwaway compatibility at every intermediate step. Declare where temporary breakage is acceptable, keep touched-area checks strong, and run full static and runtime verification at completion.

## principle-prove-it-works

**Trigger:** Before calling work done. Check the real artifact: run the feature, inspect the actual value, and review the diff. Compilation, timestamps, cached output, and self-reports are weak proxies. If a check fails, verify the observation method too. Script repeatable checks and preserve their evidence when future audit needs it.

## principle-redesign-from-first-principles

**Trigger:** Integrating a new requirement into an existing design. Read all affected files, then ask what the design would be if the requirement had been foundational. Propagate it through types, docs, examples, and rationale. Think through the whole redesign, then deliver it in checkable increments.

## principle-separate-before-serializing-shared-state

**Trigger:** Concurrent actors may write the same file, branch, key, or object. First determine whether they need shared state at all. Give independent facts separate files, keys, branches, or directories and merge at read time. When one shared target is a real invariant, serialize structurally with one writer, a lock, sequential phases, or compare-and-swap. Instructions do not prevent races.

## principle-sequence-verifiable-units

**Trigger:** A sweep, migration, repeated edit, stacked commit, or multi-step delivery. Split it into small units that each end in a checkable state. Establish a known-good state, make one change, run the check, then continue only when green. Order delivery so reviewers can verify each step.

## principle-subtract-before-you-add

**Trigger:** A proposed fix adds a layer, option, dependency, or mechanism. First ask what can be removed or simplified to solve the same problem. Prefer deletion when it restores correctness and clarity without losing required behavior.

## principle-test-behavior-not-implementation

**Trigger:** Writing or reviewing tests. Assert observable contract and behavior, not private calls, incidental ordering, or internal shape. Prefer a real execution path over mocks. Keep tests stable under a valid refactor.

## principle-type-system-discipline

**Trigger:** Modeling data or editing typed code. Make invalid states hard to construct. Use discriminated unions for variants, branded values after boundary validation, and the simplest total type that avoids forced casts and impossible-state checks. Treat external data as unknown. Prefer schemas and inferred types over hand-maintained guards. Narrow with discriminants before casts, use exhaustive checks, and prefer `satisfies` to widening assertions. Name arguments with objects except on hot paths.
