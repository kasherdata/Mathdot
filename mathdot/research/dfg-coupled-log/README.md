# Coupled-log grazing DFG coordinates — research only / HOLD

This directory records an isolated numerical experiment, not an engine implementation. The previous aligned uniform DFG bake was held because certain grazing/smooth materials regressed relative to the actual legacy-safe runtime table. The present experiment evaluates a conditional supplemental patch and a single-lookup global remapping against the actual native Radeon legacy-safe table and the validated aligned table. Same native Schlick-Smith/G_Vis integral, no changed BRDF. No GPU sampling, real material, frame timing or engine upload was done by this lane.

## Reproduce

From this directory: `node fixture.mjs > rerun.json`. The exact V8-tested function body is wrapped for Node input/output with strict SHA256 checks. It reads the public synthetic files already in this repository; no private game assets, no extra dependencies. Runtime will vary; offline work integrates 2,048 + 16,384 table nodes and 1,516 independent arbitrary-coordinate queries. Progress JSON goes to stderr; full numerical result goes to stdout. `results.json` is the actual V8 result.

Baseline provenance:
- Legacy safe actual native Radeon RG16F 128²: `../prebaked-native-dfg/clamp_old.bin`, 65,536 bytes, Git blob `72408506a99c8a6d1ae9dd44a6604be64d43540c`, SHA256 `b81ab739bf49f8821f73bd174e1291860afd3fa20538435767d808d5db962188`.
- Aligned offline RG16F 128×129: `../native-dfg-compact/dfg-rne-128x129.rg16f`, 66,048 bytes, Git blob `37a455ad77716a7745709502123db0aeb12e52a3`, SHA256 `6bfa6b24e8df2ec66c57effcd3550f4754bcdd6be0a470f09a52192b61067769`. Only first 128 rows read: aligned 65,536-byte SHA256 `2a4295d0a511e9bf5f734d9c1d7d56a07def1b7493e9406e1712e5b0a7e5a9a1`.
- Oracle adapted unchanged from `../prebaked-native-dfg/arbitrary_coordinates.mjs` (Git blob `8e55c51a07e7f0d292b61304cf83d5740cad9379`), reference code in fixture. Native kernel provenance remains in `../native-dfg-audit` and `../native-dfg-compact`. No claim of novel underlying BRDF.

## Mathematical mapping

Let v=max(NoV,1e-4), r=roughness in [0,1]. The Schlick k=r²/2 term and grazing scale suggest q=r/sqrt(v), so sample normalized log coordinate y=log1p(q)/log1p(1/sqrt(v)). Exact inverse at nodes is r=sqrt(v)*expm1(y*log1p(1/sqrt(v))). Thus r=0 and r=1 are explicitly represented for every v. Both new atlases store roughness ascending Y, unlike ordinary DFG.

- Supplemental atlas 32×64 (8,192 bytes RG16F): v∈[.0001,.03125], log v normalized to x, blend to ordinary aligned sampling from v=.015625 to .03125 with 1-smoothstep. Earlier truncated-q blend failed to resolve residual grazing error; this version covers full roughness.
- Global atlas 128² (65,536 bytes): x=.5*log(v/.0001)/log(10000)+.5*(v-.0001)/.9999. Monotone; inverse solved at build time by bisection45. Normalized y as above. One lookup, no blend.
- Endpoint atlas sampling UV=(vec2(x,y)*vec2(nx-1,ny-1)+.5)/vec2(nx,ny), clamp, linear LOD0. Atlas values q32 quadrature and explicit binary16 round-to-nearest-even (positive finite bounded inputs), exact zero handled. Samples modeled with double bilinear; actual sampler fractions not measured.

## Independent numerical gate

Root's published 736 queries (256 uniform, 256 log grazing/smooth,128 cell midpoints,96 endpoints) plus 780 separately seeded holdouts (300 inside,200 mixed,100 edge,80 seam,100 rough). All 1,516 q48/q96 arbitrary-coordinate oracle evaluations converged, max disagreement 3.093014844246511e-9, no q192 fallback. Exact r=0 limits. Node spot q32→q96 max4.613e-9 patch /1.171e-8 global; zero nonfinite/unphysical nodes. These are spot checks, not a full q96 node certificate.

AB error is max(abs(A−truthA),abs(B−truthB)). Full compensated F0=.04,.2,.5,.95 uses native scalar formula assuming f90=1. Values below are absolute errors, lower is better.

| Method | Mean AB | Worst AB | Strict worsens vs old* | Worsens >.001 |
|---|---:|---:|---:|---:|
| Actual legacy-safe | .03635097499 | .28714359961 | — | — |
| Ordinary aligned | .02898415706 | .34088961631 | — | — |
| Supplemental | .00029956656 | .00418233681 | 3 | 1 |
| Global coupled-log | .00012311534 | .00071753556 | 1 | 0 |

*strict worsening greater than 1e-12. Not a proof of universal improvement. Worst remaining supplemental regression is v=1,r=1 outside patch, old error .00265360069005→.00418233680995, delta +.00152873611989 (recorded exact in results). Global's one tiny AB regression is a uniform case, max delta .00009594473425; largest absolute error .00071753556112 occurs in mixed holdout. The fixture records coordinates only for regression >.001, so the exact coordinates of subthreshold global worsening are not captured, and global worst list is empty. Worst compensated delta .00005864139909 at F0=.04; none >.001 over 6,064 evaluations. Strict F0 worsening counts 30/2/1/2 of 1,516 for .04/.2/.5/.95. Full per-group results include old, aligned and new means/maxima, and regression counters. Supplemental compensated max delta .00038902118442, zero >.001.

## Cost and disposition

Global mapping same texture memory and one sample, but roughly three log2 evaluations, inverse square root and division plus arithmetic per shaded pixel. Supplemental adds 8 KiB, texture binding/lookup and blend, and cannot solve non-grazing endpoint defects. Actual GPU performance unknown. A cheaper fourth-root NoV/sqrt roughness warp is independently under test and should be preferred if its accuracy and timing suffice; this is a comparator, not a promotion.

HOLD until independent fresh off-grid cases, full node convergence, native Vulkan sampler at arbitrary coordinates (hardware fractional precision), controlled dielectric/colored/partial metal, exact white/toon/unlit controls, defaults and actual upload-failure fallback tested. On integration shader coordinate selection must be tied to successful upload, not requested setting. Existing Forward+ scene shader initialization happens before DFG upload; a request-defined remap would sample legacy texture incorrectly on fallback. Keep default false, no main/engine changes. No startup or runtime speed claim.
