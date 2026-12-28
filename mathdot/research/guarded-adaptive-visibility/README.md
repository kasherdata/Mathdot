# Guarded adaptive visibility (HOLD)

Research-only finite-lattice experiment, not an engine feature. No GPU timing or physical irradiance claim.

## Domain and derivation
Uniform 256×256 integer emitter sample locations; blockers are complete integer disks; every visibility query is binary. Reference exhaustively queries all 65,536 locations. For each dyadic rectangle, if distance from disk center to its farthest corner is at most the radius for any disk, classify blocked; if nearest-distance squared exceeds radius squared for every disk, classify visible. Otherwise split or mark unknown. These comparisons and areas are exact in JS binary64 for the bounded integer fixtures. This is not a proof for general scene coordinates or continuous emitters.

Let V be exactly known visible mass and U unknown mass. The true finite-grid fraction lies in [V,V+U]. Return its midpoint if U≤0.04. Otherwise all unknown leaves have equal size; independently choose a leaf and a point uniformly with replacement under the ideal IID model. Residual visibility is Bernoulli(p), so total fraction is V+U p. At 12 fixed checkpoints n=8,16,...,16384, invert the binary relative entropy inequality n D(q||p)≤log(2K/δ), K=12 and δ=.01. Chernoff's two-sided tail bound and a union bound yield simultaneous coverage at least 1−δ under ideal IID, exact real arithmetic. Stop only when transformed interval radius ≤.02; otherwise refuse at cap. This is probabilistic NOT a deterministic error bound: the result includes a real accepted error above tolerance. Numerical interval inversion has a small expansion but is not formally outward-rounded, so do not claim certified floating-point statistical coverage. Xorshift deterministic runs are reproducible simulations, not proof of IID. A budget for one estimate cannot be silently extended to all pixels or frames.

## Gate and tuning
Compute a depth-2 coarse partition. If U>.5 and normalized disk perimeter sum >16 choose fixed 4500-sample Clopper-Pearson baseline, otherwise depth-5 partition and residual estimator. Include coarse classification work. Compare fixed CP, whole-domain adaptive KL, deterministic depth-refined bracket, and ungated depth-5. Seeds1–5, eight original scene families, two repeats (80) tune depths2–6 and thresholds8,10,12,14,16,∞. A preliminary threshold8 tie choice performed poorly on intermediate seeds21–32 due to grazing false gates; final tie-break prefers higher threshold with fresh heldout seeds41–52, 10 families, six repeats (720). This is heldout synthetic, not broad empirical production validation. Source contains exact fixtures and sample seed derivations.

## Heldout summary
| Method | Combined disk visits | Mean rays | MAE | Max accepted error | Noncoverage / bad accepted |
|---|---:|---:|---:|---:|---:|
| Fixed CP | 69781944 | 4500 | .0035633 | .0226992 | 4 / 1 |
| Full adaptive KL | 120397252 | 7534.22 | .0057172 | .0149728 | 0 / 0 |
| Deterministic | 85330836 | 0 | .0006039 | .0089264 | 0 / 0 |
| Ungated depth5 | 33006796 | 551.69 | .0025890 | .0145226 | 0 / 0 |
| Gated depth5 | 29124046 | 629.52 | .0027552 | .0226992 | 1 / 1 |

Every method accepted all 720; geometric bracket violations zero. Gated work proxy −58.26% vs fixed CP; −11.76% vs ungated, at slightly larger error and more rays. Gated checker proxy 16,649,352 vs ungated 20,895,774, fixed 16,552,584. Grazing all hybrid but extra overhead 125,484 vs ungated 117,570; one dense seed's six trials gated 203,018 vs ungated 93,638. No universal improvement. Counts are actual number of disk examinations in the two categories, but sum is only a crude work proxy: class/point tests differ, no memory, arithmetic, divergence, traversal or timing model; no BVH or renderer was tested.

## Controls
* Perfect correlation: all observations equal one fair random bit, true marginal p=.5. All-zero branch stops at n=256, interval [0,.02994568947], midpoint .014972844735; error .4850271553, all-one symmetric, probability of failure 1. Assumption violation illustrates why reprojected/temporally reused samples cannot be called IID.
* Naive Wald at n=8 and p=.1 all-zero probability .43046721, invalid [0,0].
* Omitted disk: actual visible .6935882568359375 vs classifier 1. Complete geometry metadata mandatory.
* Finite Bernoulli probability dynamic program, 188 cases (checkpoint cap1024, target .08, nominal δ=.05), maximum mass defect 2.91e−14. Alpha-spending worst observed noncoverage .00369280084 and bad accepted .00271297510; unspent worst .03084814 and .01101375, both still below .05 on this tested grid. Do not claim empirical failure of naive repeated KL here. DP uses floating point and is not formal numerical proof.

## Reproduce
Node.js: `node run.cjs > regenerated.json`. Standalone deterministic source regenerated exact JSON in hosted V8; floating-point transcendental functions may vary slightly across engines. Stored JSON parts reconstruct the generated object: summary.json, held.json, and concatenate dpRows-0.json ... dpRows-3.json in order; the tune.rows object is reconstructed from tune-0.json ... tune-7.json, which are single-family objects, and partitionViolations from tune-meta.json. Source includes unused earlier comparison helper, retained to preserve exact tested source. No assertion of zero statistical error.

## Primary references
- Howard et al., *Time-uniform, nonparametric, nonasymptotic confidence sequences*, https://doi.org/10.1214/20-AOS1991. General motivation for valid sequential inference; here simpler finite checkpoint spending is used.
- Clopper and Pearson, exact binomial confidence limits, https://doi.org/10.1093/biomet/26.4.404.
- Hachisuka et al., adaptive sampling in graphics, https://doi.org/10.1145/1399504.1360632.

This is an independent combination of established geometry and statistical tools, not newly proved general rendering mathematics. HOLD until true sampling semantics and outward rounding are validated, geometry supports safe bounds, a continuous/weighted target is explicitly defined, scene-level error budgeting and skeptical tests are established, and real GPU cost/quality against strong conventional pipelines is measured. Do not merge into production.
