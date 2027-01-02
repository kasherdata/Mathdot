# Sparse midpoint linked short120 candidate (isolated)

New test-only C ABI implementation selected solely in a new branch/path-scoped
hosted build. Original dense ABI v1, linked short120 wrapper, host patch/guard,
GDScript, input and audit remain unchanged. Exact original dense assembly,
physical work/geometry, merit and strict original dense true linear residual
remain inside sparse_step; GMRES64/ILU0 fixed as validated separately.
No numeric cache reuse, fallback, repairs, tolerance change or production code.
Valid prepare publishes pending state only after all checks, one Newton with
zero backtracks required for this isolated diagnostic. The mutable CSR values
are wholly overwritten on every solve and are not committed physical state.
No scene modifications before existing native scratch validation/commit.
Existing ABI reports nonlinear iterations, evaluations, backtracks, final
force residual, max *absolute* original dense linear residual, swaps0 for
ILU0. Inner GMRES stats available from separate standalone diagnostic.
 
Local C++ test (same original trace test, old original v1 ABI linked separately)
148,460 checks PASS; primary and independent sibling each 120, designated
step60 rollback, wrong-step/dt/commit/duplicate/terminal refusal.
Both raw trajectory hashes 6589b8ffd5f9d695d18dd5015dfd861c25a628871d9df615b422fd070bc5466e
identical prior independently audited evolved GMRES. Wrapper source
c186f5df23aa8b6078a5a96f7d18ea8f11d85c79e8ce3f1dc1ed1487390e5dda.
No new numerical gate or reference input. New hosted workflow stages the
candidate wrapper and pinned header privately, retains same neutral driver.
Raw capture success is not final acceptance until independent exact geometry,
work, external reference and actual dense comparisons are checked.
Separate native build timing is not a paired performance benchmark.
No user PC, no hardware GPU or whole work-order claim.
