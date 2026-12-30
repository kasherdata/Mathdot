# Perspective-correct latent material edge integration

Research-only CPU experiment. No production renderer changes or GPU measurements. Extends the affine latent edge integration by treating the perspective interpolation exactly. This is an authored material/visibility specialist, not a replacement for general scene anti-aliasing, not an independently established novel publication.

## Idea

A visible pixel can be clipped into polygons owned by two surfaces with a known, exact straight edge. Within each polygon, a material has an authored single latent scalar z; albedo, roughness and two normal slopes are affine functions of z. Perspective-correct interpolation makes z=N(x,y)/D(x,y) for linear numerator and denominator, D>0 throughout. Instead of evaluating the expensive shading function across many uniformly spaced samples, integrate in latent probability space with a few weighted samples.

Triangulate each polygon. Sort the three triangle vertex scalar values z0<=z1<=z2 and let di be their positive represented denominators. Define pi(t)=di(zi-t). The set z<=t is the intersection of a triangle with a half-plane, because D>0. For z0<t<z1 its normalized area is (-p0/(p1-p0))*(-p0/(p2-p0)); for z1<=t<z2 its area is 1-(p2/(p2-p0))*(p2/(p2-p1)). Below/above support clamp to 0/1. Constant triangle is a point mass; the full polygon CDF is an area-weighted mixture. The derivative follows analytically. For continuous distributions, the area-integrated shade is A times integral_0^1 shade(Q(u)) du, Q the generalized inverse CDF. Positive Gauss-Legendre weights give bounded sample weights. Use 2 or 4 nodes per visible surface, with a bracketed Newton solve (up to eight iterations, midpoint guard, reference bisection fallback). No claim that 4 nodes are universally enough: narrow highlights and rapidly varying decoded material need further quadrature or normal filtering.

## Reproduction

Run `node experiment.mjs` with Node.js 18+; results.json records deterministic V8 F64 raw squared-error sums. The standalone program is the original deterministic experiment extracted into a function wrapper. Independent reference is 12x12 and 24x24 product Gauss integration over each triangle, one pair refused when the reference failed convergence threshold. 900 authored two-frame trials (1,800 nominal frames; 1,798 accepted), five material families, independent linear-fractional latents, modest positive denominator range, edge moves 0.1 pixel. Direct lighting GGX-like scalar BRDF reference; no texture fetch, visibility reconstruction, shadow, postprocessing, real scene or native render. Standard fixed MS8/16 positions with actual shade per sample are stronger than ordinary per-pixel shading; the exact geometry/latent provenance is privileged input and must be paid for in a production comparison.

Linear-radiance RMS error (lower is better; 4-node means per surface, at most 8 shades):

| family | exact area and center shades | affine moment approx | perspective 2 nodes | perspective 4 nodes | fixed 8 | fixed 16 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| matte | .001362 | .000341 | .0000860 | .0000135 | .006280 | .003623 |
| polished | .023513 | .006119 | .003456 | .000849 | .030680 | .028309 |
| constant | ~0 | ~0 | ~0 | ~0 | .016707 | .014952 |
| very glossy (limited latent range; 358 frames) | .022101 | .009377 | .006113 | .000883 | .011253 | .010418 |
| broad normal slope | .003666 | .000841 | .000394 | .0000793 | .005404 | .004882 |

Motion residual RMS for polished .000102 vs fixed-16 .028429; matte .00000609 vs .004483. Extreme-gloss maximum absolute error .01046, not a universal bound. The earlier affine study had a broader gloss family that regressed; it remains a negative control. Fixed-MS sample positions are not temporal reconstruction. Constant family is solved by exact coverage alone.

Across 14,368 Newton shading nodes, 67,926 counted iterations (4.73 average), 1,337 midpoint guards, one fallback to bisection. The maximum pre-fallback CDF residual is 0.050815; the fallback is necessary. Error sums closely match the 24-step inversion. Some reference-converged samples have small but nonzero numerical reference error. Arithmetic and solve overhead can easily exceed sample savings; benchmark shader-shaped real GPU implementation including geometry metadata, clipping, provenance and scheduling, and compare against analytic coverage, stochastic/TAA and strong actual engine rendering at equal total frame time.

## Deployment boundary

At import, certify the authored texture latent representation and retain ordinary material fallback; during rasterization use actual visible straight-edge provenance and correct perspective interpolation. Unknown occlusion, discontinuous materials, decoder clamps, texture tiling boundaries, multi-latent/noisy maps, nonpositive or uncertain denominator, discontinuous BRDF and unsupported shader effects must fall back. This experiment is not a certification of F32/GPU arithmetic, nor of full nonlinear material reconstruction. For actual use, implement a quantile residual/error guard, finite precision validation, and opt-in native tests; do not assume the simulated single-edge input is obtainable cheaply. No PC testing or changes to Claude's working files. 
