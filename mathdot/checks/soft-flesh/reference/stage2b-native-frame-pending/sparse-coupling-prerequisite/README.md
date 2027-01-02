# Global shared-face sparse comparison (source-only)

This is an original **CPU mathematical prototype** for the next narrow private
native fixture. It is not a production solver or a claim that the curved-pad
work order has passed. No GPU/engine/visual/PC timings were performed here.

## Exact algebra

For retained tangential DOFs, let D be positive diagonal structural stiffness
(actual node mass times floored structural hold), P the nonnegative protected
hold contribution, S the globally assembled Q1 support stiffness, alpha>=0,
Mbar=M*(1+dt*drag), c=dt*(dt+lag). The existing two-cell model uses

    K = (D^-1+alpha*S^-1)^-1 + P
    A = Mbar+c*K.

For alpha>0, Woodbury gives K = D-alpha D (S+alpha D)^-1 D+P.
The equivalent augmented matrix is

    H = [ Mbar+c*(P+D),   -sqrt(c*alpha)*D ;
         -sqrt(c*alpha)*D, S+alpha*D       ].

Eliminating its auxiliary block gives exactly A. Each face contributes
ks*h*h/36 times the 4x4 Gram matrix with rows 4,2,2,1; 2,4,1,2;
2,1,4,2; 1,2,2,4. Local eigenvalues 1,3,3,9 give the exact-real spectral
bound S >= diag(sum incident weights). Owners have separate node IDs; no
cross-owner incidence or coordinate-weld. No dense inverse, no independent
cell condensation, no regularization. alpha=0 returns ordinary diagonal
metric exactly.

The sparse primal box solver minimizes the augmented quadratic in
(q-target, auxiliary) under exact represented box bounds on q. It starts
feasible, solves reduced free systems, adds the earliest blocking bound,
releases the largest wrong-sign multiplier with deterministic tie order, and
refuses repeated working sets and finite iteration/correction caps. All active statuses count, including
an active coordinate equal to target but carrying a nonzero multiplier;
only an already feasible untouched target has zero corrections. Factor
backward residual, objective positivity, strict feasibility and global
Schur KKT are checked. Original 64*binary32 epsilon multiplier is retained,
using max(Mbar+cP) <= ||A||inf (a stricter lower bound).
Auxiliary residual is charged to the KKT budget using
||e||2 <= ||r||2/lambda_min(S+alpha D).
The original 1e-6 relative pivot guard is covered by stronger analytic
sufficient eigenvalue bounds on S, C=D^-1+alpha*S^-1 and A. These proofs
are exact-real inequalities, evaluated in binary64; this is **not** directed
rounding or a rigorous binary32 forward error certificate. The CPU comparison
uses scipy SuperLU, not a GPU sparse Cholesky or a deployment performance claim.
The matrix must be constructed via the provided validated face assembly;
arbitrary S/lower-bound arrays are not a trusted external API.

## Validation

    OPENBLAS_NUM_THREADS=1 python test_sparse_q1.py --raw <actual-result.json>

Raw input pinned by SHA-256 db5ecc4ce6c44a507a39e6520b32eea51dbe880d95bae47a53fc98899f71c9d7:
actual hosted linked Mathdot two-cell record, artifact 18443756361, already
independently audited. This study replays only tangential retained-base
algebra from actual native bytes, not entire renderer, frame transaction or
cell solver. It compares all 134 accepted steps / 268 base-axis solves against
the native capture. No new hardware result is asserted. See results.json.
Synthetic 2x2 (four faces, nine retained nodes, degree-four center),
3x3, irregular 4x4 with two removed faces, and 8x8 use independent ordinary
dense double compliance and L-BFGS-B + exact fixed-face dense solve baseline.
240 extra adversarial near-bound cases exercise blocking and releases. Separate
owner and alpha0 checks and negative input/cap controls are included.
Matrix sparsity counts concern storage before factorization fill-in only.

## Next true native acceptance, explicit limitations

First construct exact 2x2x1 slab h=1/32 with eight mesh vertices and conforming
builder, 18 generated points/9 retained (center degree four, mass/area four
times a corner); retain incidence and owner checks, no physical cell overlap,
four native per-cell force/pressure rows and exactly once transfer per
incidence. Existing finite static flat holder, exact axis plane, native
nonzero inward crossing, rollback/sibling and cap8 stay. Prefer a gravity
release after accepted startup for meaningful scratch motion, with actual
frame-size measured. Preserve one/two-cell archived receipts, run those
regressions unchanged. Native sparse GPU factor/storage/dispatch,
float32 conservative residual bounds and exact transaction integration
are not implemented; those require separate reviewed changes. The current
prototype is axis-aligned only, not finite curved/two-sided non-axis contact,
Jacobian/volume acceptance, skin deformation, or two-pad macroscopic motion.
Irregular support footprints are synthetic incidence tests, not curved pads.
No deployment or main-branch code changed.
