# Cached derivative / source pre-gate for visibility-guarded affine interpolation (research HOLD)

This follow-up is a synthetic V8 CPU research artifact, not engine or GPU code, not general frame generation, and not an actual performance measurement. The preceding experiment is [guarded-frame-interpolation](https://github.com/kasherdata/Mathdot/tree/review/guarded-frame-interpolation/mathdot/research/guarded-frame-interpolation), review commit `15194205487418a08045a0699a0e2a8ce33160d5`. Current branch base: `7df6d469a98356061a34e3b6bce1555cc23f42b9`. No engine files or default settings are changed.

## Motivation, source and prerequisites

The first guarded interpolation fixture reliably rejected aliasing but used source color/ID taps and reevaluated material derivative bounds even in high-frequency cases that accepted no pixels. This test moves these checks before source fetch, caches invariant triangle/material quantities, and explores a bounded rescue path when both source intervals are too wide individually.

Primary precedents: J. Shade et al., SIGGRAPH 1998, [Layered Depth Images](https://www.microsoft.com/en-us/research/publication/layered-depth-images/), on image-based warping and disocclusion; H. Jiang et al., CVPR 2018, [Super SloMo](https://openaccess.thecvf.com/content_cvpr_2018/papers_backup/Jiang_Super_SloMo_High_CVPR_2018_paper.pdf), on flow warping and visibility masks. The present simple fixture is not either paper's algorithm and does not compare against their actual implementations. The baseline and candidate use the elementary scalar bilinear interpolation remainder from prior Mathdot research.

All assumptions remain explicit and essential: trusted target-time projected triangle geometry/depth and stable opaque layer ordering; exact affine projected motion/triangle barycentric transport; stable exact source triangle/material IDs; static, unclipped C² scalar material with source screen-space derivative bounds; trustworthy unknown-motion foreground swept AABB if available or refusal where not. The visibility proxy is a real computation, not free. No method in this fixture infers these facts from endpoint flow or image matching.

For unit pixel spacing, sequential 1D interpolation remainders with convex weights give:

    error bound r = (Hxx α(1−α) + Hyy β(1−β))/2,

where Hxx, Hyy bound absolute second derivatives of the same smooth source color function, and α,β are the fractional pixel coordinates. All nonzero-weight source taps must belong to the same material/triangle or the estimate is not a valid evaluation of that function. A valid source interval contains the true target material color under the trusted metadata contract. Two-source intersection is also valid. Candidate accepts midpoint only when the interval radius ≤ε = 1/255.

## Compared policies

* `old`: previous guard, both endpoints, repeated derivative evaluation, read color and ID together; intersect any valid intervals. This is a synthetic research comparator, not an actual renderer.
* `bothCached`: same two-valid-interval rule with cached per-source-triangle derivatives, cached target determinant/material checks, lazy position/fraction/radius plan, ID-first short-circuit validation, then color reads for valid tap sets. This is the **stronger comparator**, isolating incremental pre-gating gains from simple caching.
* `strict`: if the source's raw interpolation radius already fits ε, try it first (smallest radius first), accepting the first individually sufficient valid interval; avoid fetching other sources if this succeeds. Otherwise skip sources with raw radius above ε.
* `pre2`, `pre4`, `pre8`: same individually sufficient early return, then a bounded rescue for remaining candidate endpoints whose radii are ≤2ε, 4ε, or 8ε, respectively; intersect retained valid source intervals, accept only if final radius ≤ε. If an earlier individually sufficient source fails ID validation, try feasible others.
* `preAll`: same early return, else rescue all remaining feasible source footprints. This is not necessarily equivalent to always intersecting because it early-outs on a single source.

For valid static material and correct source IDs, one valid source bracket is sufficient. Checking a second source is therefore redundant for the exact-real proof, but not for discovering a broken provenance assumption (see negative control). Radius-based rescue caps are efficiency heuristics only; refusal preserves correctness on valid inputs, but coverage preservation is not a theorem.

Plan phase computes projected source coordinates, checks offscreen footprint and computes raw radius using cached bounds before any source buffer reads. The actual tap list is built lazily when a source is read. ID check short-circuits on the first invalid ID, so color is read only after all needed IDs are correct. This counts separate nominal accesses; actual cache/bandwidth behavior depends on layout and GPU/compiler, and ID+color might be fetched together in production. Cached target degeneration/material state are computed once per triangle per test scene, rather than per pixel.

## Reproducibility and tune/heldout protocol

    node run.cjs > regenerated-results.json

`run.cjs` contains the exact deterministic function augmented only with a stdout/exit-status wrapper. `results.json` is complete compact raw JSON output (including every per-family tuning/held-out counter and negative control). A separate V8 reevaluation of the same stored function serialized byte-identically.

Tune: original eight scenario families from the previous test, seeds 1–8 (196,608 target point samples). Freeze the least nominal tap-cost policy preserving at least 99.8% of the accepted count of the strong cached-both baseline. Threshold candidates predeclared in source. This selects `pre2` in the tuning set:

| Policy | Accepted | Nominal separate ID+color lookups |
| --- | ---: | ---: |
| old | 117,753 | 1,228,390 |
| bothCached | 117,753 | 1,091,340 |
| strict | 116,794 | 385,594 |
| pre2 | 117,753 | 469,713 |
| pre4 | 117,753 | 493,740 |
| pre8 | 117,753 | 494,727 |
| preAll | 117,753 | 818,374 |

Strict loses 959 accepted tuning points vs the cached-both mask (0 gains), below the 99.8% requirement. The chosen 2× rescue preserves the whole tuning mask. This tuning family is the same synthetic generator as the earlier lab, not blinded production data.

Heldout: seeds 21–40 on all eight original scenarios plus two newly constructed families (near-threshold texture scale, and high-frequency material with integer-aligned projected translations), 200 scenes of 64×48 =614,400 target pixels. Heldout seeds and two new family constructions were outside tuning; no claim of a statistically representative game workload. The direct analytic target frame from the prior fixture is the reference including unknown nonlinear motion and changing material controls. No actual GPU rendering or human image rating.

## Heldout results

| Policy | Accepted | Mean absolute error on accepted | Max accepted abs error | Lost / gained vs cached-both mask | Nominal separate ID+color lookups |
| --- | ---: | ---: | ---: | ---: | ---: |
| old | 396,522 | .00014952099 | .00383720006 | N/A | 4,301,794 |
| bothCached | 396,522 | .00014952099 | .00383720006 | reference | 3,806,263 |
| strict | 396,254 | .00014872244 | .00383720006 | 268 / 0 | 1,472,595 |
| pre2 | 396,522 | .00014946772 | .00383720006 | **0 / 0** | **1,764,753** |

Chosen pre2 preserves the exact pixel-level accepted mask against cached-both (not just equal counts): 396,522 accept / 614,400 (64.5381%), 217,878 refuse (35.4619%). Zero recorded error-bound or target-ID violations for any valid-input policy; comparison slack 1e-10, fixed fixture interval padding 1e-12. Worst accepted error .0038372 <1/255. Actual approximate accepted results differ slightly because the early one-source route need not intersect a second valid source.

Nominal separate ID/color lookup proxy falls 53.6355% vs cached-both and 58.9763% vs old. Breakdown:

| Category | old | bothCached | pre2 |
| --- | ---: | ---: | ---: |
| visibility tests | 2,211,840 | 2,211,840 | 2,211,840 |
| repeated target determinant checks | 2,211,840 | 0 | 0 |
| cached determinant checks | 0 | 720 | 720 |
| cached material checks | 0 | 760 | 760 |
| repeated derivative terms | 1,957,648 | 0 | 0 |
| precomputed derivative terms | 0 | 3,040 | 3,040 |
| source tap locations (old reads color+ID) | 2,150,897 | N/A | N/A |
| ID lookup count | N/A | 1,993,648 | 933,292 |
| color lookup count | N/A | 1,812,615 | 831,461 |

These are counts of different operations, not interchangeable costs. The target proxy, near-edge/unknown envelope checks and per-pixel position/fraction planning remain. Actual work includes 1,037,876 pre2 plan calls, 513,106 source read calls, 148,453 source plans skipped by radius and 82,251 ID-rejected read attempts. Conditional branches, metadata, allocation, cache locality, memory layout, source ID buffer overhead, rasterization and refusal handling are not timed.

### High-frequency behavior is conditional, not blanket rejection

Heldout subpixel high-frequency family: cached-both attempts 816,489 separate ID/color lookups but accepts zero; pre2 accepts zero and performs **zero source lookups**, skipping 117,046 high-radius plans before fetch. Geometry/visibility prepass and arithmetic planning overhead still exists.

New high-frequency integer-aligned motion family: pre2 accepts **60,140/61,440**, exactly matching cached-both, and uses 161,120 nominal lookups vs 268,720. At integer-aligned source coordinates, the exact-real interpolation radius is zero even for a high derivative bound. A material-wide frequency cutoff would unnecessarily reject these valid transports. The near-threshold family has 42,404 accepted, preserved exactly; pre2 428,764 lookups vs cached-both 807,778.

## Explicit negative controls

1. **Corrupted static-material provenance / exposure:** keep valid triangle IDs but force endpoint color buffers to .15 and .85 while declaring the same static material. True synthetic target color .3446171362. Always intersect cached-both refuses inconsistent intervals; early one-source pre2 accepts .15, error .1946171362. This is a deliberate invalid-input case, outside the mathematical premise, and proves the cheap early-out loses a useful independent consistency signal. In production only use with truly validated unchanged material/exposure/lighting state, not image matching; retain second-source sanity checks for uncertain sources or consider an audited mode.
2. **Lost intersection possibility:** two intervals with radii 3ε centered .4892156863 and .5107843137 intersect at midpoint .5, radius .0009803922 (=ε/4), so the old intersection accepts. Both raw radii exceed the pre2 rescue cap; it would skip both. Thus exact accepted-mask equality above is an empirical heldout result, **not a theorem** or universal equivalence. The failure mode is extra refusal, not unsafe acceptance under the valid contract.
3. The previous experiment's two-identical-endpoint-frames/IDs but differing mid-time unknown occluder remains a fundamental negative: unknown/no-envelope family refuses all targets in this test. Neither caching nor the early radius check creates target visibility information. Dynamic-material and offscreen conditions still require refusal or reliable target data.

## Performance and promotion gate

At best accepted pixels avoid some target full shade, but the candidate must shade/refuse-fallback 217,878 pixels (35.46%) in this synthetic mixture and still perform proxy geometry and metadata work for all target pixels. If full rendering already has target prepass P, full nominal cost P+N·S and reuse nominal P+G+(N−A)·S require A·S>G. If candidate needs extra prepass work P_extra the requirement is A·S>G+P_extra. S is not constant across complex shader workloads, and unknown source buffer costs/storage/divergence and fallback masks are not modeled. Only real GPU timings on representative game scenes, at matched outputs/settings, can validate net savings.

No generic frame generation, no perspective-correct 3D transport, no arbitrary texture derivative metadata, no dynamic shadows/specular/view dependence, no antialiasing/temporal history or unsupported visibility assumptions. Exact-real interpolation bound and binary64 synthetic checks are not an outward-rounded coverage/precision theorem for a real renderer. Actual implementation must verify current geometry/IDs/material content and exposure generations, conservative motion/depth and screen derivative bounds, source footprint filtering/raster precision, and true fallback shading. **HOLD; never enable by default on this evidence.**
