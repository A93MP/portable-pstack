# Refactoring

1. Establish the behavior contract before moving code. Capture it with a characterization test, snapshot, or replay. Types and lint alone do not pin behavior.
2. Name the structural problem and desired shape. If behavior needs to change, split that work into a separate feature or bug fix.
3. Remove dead paths and redundant wrappers before adding structure. Avoid indirection that does not make the code easier to understand.
4. Move code in small slices while keeping the behavior pin passing. For API changes, migrate callers and remove the old API in the same change; do not keep parallel compatibility paths without a concrete requirement.
5. Check every rename in code, strings, and documentation. Verify on the real surface and compare old and new outputs for larger changes.
6. Keep the refactor only if it reduces reader effort. Report the contract held, structural change, equivalence evidence, and discarded work.
