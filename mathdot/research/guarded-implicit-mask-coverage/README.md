# Guarded analytic line/conic mask coverage, including linear shutter translation (CPU research)
 
Primary background: Chris Green, *Improved Alpha-Tested Magnification for Vector Textures and Special Effects*, SIGGRAPH 2007, https://steamcdn-a.akamaihd.net/apps/valve/2007/SIGGRAPH2007_AlphaTestedMagnification.pdf ; Charles Loop and Jim Blinn, *Resolution Independent Curve Rendering using Programmable Graphics Hardware*, SIGGRAPH 2005, https://www.microsoft.com/en-us/research/wp-content/uploads/2005/01/p1000-loop.pdf . These motivate scalable vector decals/glyphs and derivative-based antialiasing. The following exact low-order distribution formulas, quadratic remainder bracket and projection strategy are a limited original synthesis of elementary established mathematics, not a novelty or broad image-enhancement claim.

## Scope and spatial proof

Known authored affine line or positive-definite elliptical implicit mask, transformed into unit-circle coordinates. Uniform area pixel footprint is p+s u+t v, s,t in [-1/2,1/2], with nonzero affine determinant. Coverage = fraction whose authored mask field is ≤0. For ellipse, F=||p+s u+t v||²−1 = F0+g_x s+g_y t+Q; F0=||p||²−1, g_x=2 p·u, g_y=2 p·v, Q=||s u+t v||². Convex quadratic remainder has minimum0 at center and maximum at a corner E=(||u||²+||v||²+2|u·v|)/4. For affine line F is already linear and E=0. Containment yields

lo = P(g_x s+g_y t ≤ −F0−E) ≤ true coverage ≤ P(g_x s+g_y t ≤ −F0) = hi.

These probabilities are exact CDFs of the sum of two independent centered uniforms of widths a=max(|g_x|,|g_y|), b=min(...). Let T=threshold+(a+b)/2. If T≤0 return0; if T≥a+b return1; if a=0 handle constant field; if b=0 return clamp(T/a,0,1). Else CDF piecewise T²/(2ab) for T<b; (T−b/2)/a for b≤T≤a; 1−(a+b−T)²/(2ab) above a. Use exact trivial whole-footprint inside test (all corners inside, convexity) or outside test (closest point of affine parallelogram to circle center outside/on unit circle; boundary tangency has zero area). Width0 gives exact coverage.

Two quality modes:
- Midpoint estimate when interval half-width≤0.01, else ordinary smoothstep. Guarantees absolute error ≤0.01 on accepted cases, but can worsen an already excellent baseline and switching can affect motion.
- Preferred conservative **projection**: clamp ordinary smoothstep to [lo,hi] wherever bracket is valid. For true value in [lo,hi], this projection cannot increase absolute error relative to the original estimate (by monotonicity on either side), even if interval is wide. If interval width≤0.01, it additionally guarantees absolute error≤0.01. This is pointwise only: temporal differences can worsen even when both frames improve. Unknown/non-smooth/multiple-edge/corner input does not supply an admissible line/conic bracket and must preserve ordinary filtering; do not claim arbitrary raster SDF curvature or gradient metadata.

Scope: known analytic masks and affine footprint only; no texture compression/quantization, perspective-warped UV footprint, dynamic occlusion, varying radiance, alpha-tested stochastic lighting, or TAA history claims. No invented vector detail from pixels. With constant premultiplied color the coverage error transfers linearly, but varying shading/materials do not share this guarantee.

## Spatial numerical experiment

Fixed seed, six families ×1,400 held-out rotated/sheared fractional footprints: exact line; fine circle; anisotropically transformed ellipse; large conic footprints; near-center (weak implicit gradient); and deliberately unsupported corner with naive one-edge surrogate. Reference for line/corner clips the actual parallelogram polygon against exact half planes. Independent reference for ellipse transforms footprint into unit circle space and sums signed triangle-sector contributions along each polygon edge split at its circle intersections (no CDF or Taylor bracket used). Additional 12 per family, 72 total, independent 256² midpoint masks agree with analytic reference within 0.0004771. Binary64, no outward intervals. Known-shape bracket violations 0, projection worsens 0. Midpoint accepts 5,269/8,400, max accepted error .0090312. Projection certification width≤.01 covers 5,042 cases. Fine circle mean projection error .0014114 vs derivative smoothstep .0156921; anisotropic ellipse .0041906 vs .0194826; broad footprint .0503362 vs .0600285. Exact line error essentially numerical roundoff vs smoothstep .0173358. Both baseline variants use the same exact implicit value/gradient and common interpolated alpha formulas (fwidth-like clamp or smoothstep), not a claim of actual Godot curved vector texture baseline. Ungated midpoint can miss huge fraction (~.497) and naive single-edge corner approximation reaches .4547 wrong coverage. Refusal preserves baseline for corner. Near-center midpoint hybrid can slightly worsen pointwise quality; projection never does under valid bracket. Near-center projection motion-error mean .0186315 vs smoothstep .0177497 worsens despite pointwise guarantee: keep this negative evidence. Other line/small/anisotropic families improve moving-subpixel response. Metrics are simple absolute coverage and pairwise linear coverage-change error, not perceived color or rendered FPS.

```json
{
  "line": {
    "queries": 1400,
    "accepted": 1400,
    "boundViolations": 0,
    "maxAccepted": 2.1094237467877974e-15,
    "maxBracket": 0,
    "acceptedCandidate": 7.357592114750007e-17,
    "acceptedSmooth": 0.01733577547840689,
    "acceptedLinear": 0.028965767911810027,
    "allHybrid": 7.357592114750007e-17,
    "allSmooth": 0.01733577547840689,
    "allLinear": 0.028965767911810027,
    "ungatedRefusedFailures": 0,
    "ungatedRefusedMax": 0,
    "motionHybrid": 8.397417602471594e-17,
    "motionSmooth": 0.00942307645907595,
    "motionLinear": 0.012550724691842614,
    "gridCheckMax": 0.00014681297573232444,
    "projectionErr": 7.357592114750007e-17,
    "projectionMotion": 8.397417602471594e-17,
    "projectionWorsens": 0,
    "projectionCertified": 1400,
    "projectionCertMax": 2.1094237467877974e-15
  },
  "fine_circle": {
    "queries": 1400,
    "accepted": 1378,
    "boundViolations": 0,
    "maxAccepted": 0.008203609124499245,
    "maxBracket": 0.009758894301232696,
    "acceptedCandidate": 0.0007822374780014686,
    "acceptedSmooth": 0.015651850553847893,
    "acceptedLinear": 0.028824215426219806,
    "allHybrid": 0.0010561979418368698,
    "allSmooth": 0.015692145669348567,
    "allLinear": 0.029352094581712628,
    "ungatedRefusedFailures": 3,
    "ungatedRefusedMax": 0.011096651216926712,
    "motionHybrid": 0.0005660251306467788,
    "motionSmooth": 0.00914856302542347,
    "motionLinear": 0.012711524800158256,
    "gridCheckMax": 0.00003990543538581748,
    "projectionErr": 0.0014113879573709018,
    "projectionMotion": 0.0008296463410979308,
    "projectionWorsens": 0,
    "projectionCertified": 1291,
    "projectionCertMax": 0.009048075765521246
  },
  "anisotropic_ellipse": {
    "queries": 1400,
    "accepted": 1174,
    "boundViolations": 0,
    "maxAccepted": 0.009031154120708429,
    "maxBracket": 0.009953569880336244,
    "acceptedCandidate": 0.0008653096512240452,
    "acceptedSmooth": 0.013471366681223639,
    "acceptedLinear": 0.022611865723687535,
    "allHybrid": 0.008911511439112287,
    "allSmooth": 0.019482590691411963,
    "allLinear": 0.023466434059136957,
    "ungatedRefusedFailures": 114,
    "ungatedRefusedMax": 0.07544134947320513,
    "motionHybrid": 0.00558732428442729,
    "motionSmooth": 0.012392743847460351,
    "motionLinear": 0.011076824535296265,
    "gridCheckMax": 0.00047709937918694045,
    "projectionErr": 0.004190582303100641,
    "projectionMotion": 0.0032728587139728557,
    "projectionWorsens": 0,
    "projectionCertified": 1050,
    "projectionCertMax": 0.008528589307849832
  },
  "large_footprints": {
    "queries": 1400,
    "accepted": 432,
    "boundViolations": 0,
    "maxAccepted": 0.008323440657096882,
    "maxBracket": 0.00939334750463106,
    "acceptedCandidate": 0.0001887962555687978,
    "acceptedSmooth": 0.009905337501118314,
    "acceptedLinear": 0.026940493786343497,
    "allHybrid": 0.05703026443063677,
    "allSmooth": 0.060028511443549204,
    "allLinear": 0.07569189332110896,
    "ungatedRefusedFailures": 849,
    "ungatedRefusedMax": 0.4961314265396455,
    "motionHybrid": 0.024025259195968904,
    "motionSmooth": 0.024517236663641893,
    "motionLinear": 0.029927564804213783,
    "gridCheckMax": 0.0002146060785325199,
    "projectionErr": 0.050336179875714995,
    "projectionMotion": 0.022510393655581287,
    "projectionWorsens": 0,
    "projectionCertified": 420,
    "projectionCertMax": 0.009188965588606499
  },
  "near_center": {
    "queries": 1400,
    "accepted": 885,
    "boundViolations": 0,
    "maxAccepted": 0.005867797582425838,
    "maxBracket": 0.0065078134199392235,
    "acceptedCandidate": 0.00003840093363354237,
    "acceptedSmooth": 0.000007192270362988364,
    "acceptedLinear": 0.000007192270362988364,
    "allHybrid": 0.052742773371009924,
    "allSmooth": 0.052723045037442455,
    "allLinear": 0.05208275753808822,
    "ungatedRefusedFailures": 514,
    "ungatedRefusedMax": 0.4972555685652329,
    "motionHybrid": 0.01782195894813925,
    "motionSmooth": 0.017749715642373244,
    "motionLinear": 0.02044401777232622,
    "gridCheckMax": 0.00036785844883535646,
    "projectionErr": 0.05270300564973677,
    "projectionMotion": 0.018631469840946567,
    "projectionWorsens": 0,
    "projectionCertified": 881,
    "projectionCertMax": 0.001009928582721864
  },
  "corner": {
    "queries": 1400,
    "accepted": 0,
    "boundViolations": 0,
    "maxAccepted": 0,
    "maxBracket": 0,
    "acceptedCandidate": null,
    "acceptedSmooth": null,
    "acceptedLinear": null,
    "allHybrid": 0.05640947894727805,
    "allSmooth": 0.05640947894727805,
    "allLinear": 0.07809527728909779,
    "ungatedRefusedFailures": 637,
    "ungatedRefusedMax": 0.4547421028628418,
    "motionHybrid": 0.03228831746562422,
    "motionSmooth": 0.03228831746562422,
    "motionLinear": 0.03291039075327782,
    "gridCheckMax": 0.00007189396873186205,
    "projectionErr": 0.05640947894727805,
    "projectionMotion": 0.03228831746562422,
    "projectionWorsens": 0,
    "projectionCertified": 0,
    "projectionCertMax": 0
  }
}
```

## Extension: exact linear shutter coverage

Under explicit constant translation m across a uniform time shutter τ∈[-1/2,1/2], footprint point is p+s u+t v+τ m. Line remains affine, ellipse has nonnegative quadratic remainder E=max over the eight cube corners of ||s u+t v+τ m||². The same coverage bracket holds with CDF of the sum of **three** independent centered uniforms (coefficients g_x,g_y,g_z, g_z=2p·m for ellipse; n·m for line). Derivative/motion vector here is the known actual authored mask translation for a pixel shutter, not estimated optical flow or history reprojection.

Stable CDF3: sort widths c≥a≥b, c largest; translate threshold to T=threshold+(a+b+c)/2. Let H(t) be the integral of the ordinary non-centered two-uniform CDF of widths a,b, with zero below support. Then CDF3=(H(T)−H(T−c))/c. Use symmetry for positive centered threshold to avoid end cancellation. H(t)=0 at t≤0; for 0<t<b, t³/(6ab); for b≤t≤a, b²/(6a)+(t−b)t/(2a); for a<t<a+b, t−(a+b)/2+(a+b−t)^3/(6ab); for t≥a+b, t−(a+b)/2. Handle b=0 and a=0 separately. When all widths zero return the constant field result. This is exact for affine moving edge in real arithmetic, and conservative for moving conic. Projection remains pointwise no-worse relative to any shutter baseline under a valid bracket.

Independent moving numerical reference averages static analytic polygon/circle overlap across 256 and 512 uniform midpoint shutter samples. Four families ×480 = 1,920 held-out translated footprints; convergence max 2.41e-6, no unresolved at 2e-5 criterion. Use 3e-5 numerical comparison floor (or 4× observed convergence); not a mathematically exact quadrature certificate. Zero observed bracket violations and no projection worsening beyond comparison slack. Exact moving line within 6.31e-7 vs temporal baseline mean .0093865 (four ordinary smoothstep samples). Fine circle projection mean .0025523 vs .0094545; anisotropic ellipse .0059091 vs .0112718; broad footprints .0435772 vs .0466037. Strict projection-certified counts 480,265,187,24 respectively; majority of broad footprints remain uncertain. Unguarded midpoint error up to .48245, not acceptable. No temporal claim outside constant translation and uniform shutter.

```json
{
  "line": {
    "queries": 480,
    "unresolved": 0,
    "certified": 480,
    "boundViolations": 0,
    "projectionWorsens": 0,
    "referenceDiffMax": 0.0000012607354714644359,
    "projectionError": 9.208889524072653e-8,
    "baselineError": 0.00938651193428807,
    "maxCertified": 6.302233068744556e-7,
    "rawOvertol": 0,
    "maxRaw": 6.302233068744556e-7
  },
  "fine_circle": {
    "queries": 480,
    "unresolved": 0,
    "certified": 265,
    "boundViolations": 0,
    "projectionWorsens": 0,
    "referenceDiffMax": 0.000002001542230622988,
    "projectionError": 0.0025522649699734946,
    "baselineError": 0.009454544547193617,
    "maxCertified": 0.007933637193586862,
    "rawOvertol": 68,
    "maxRaw": 0.049477713984491634
  },
  "anisotropic_ellipse": {
    "queries": 480,
    "unresolved": 0,
    "certified": 187,
    "boundViolations": 0,
    "projectionWorsens": 0,
    "referenceDiffMax": 0.0000024012767990688744,
    "projectionError": 0.005909072975818425,
    "baselineError": 0.01127175441136447,
    "maxCertified": 0.0063850582139766965,
    "rawOvertol": 175,
    "maxRaw": 0.3834330538739922
  },
  "large_footprints": {
    "queries": 480,
    "unresolved": 0,
    "certified": 24,
    "boundViolations": 0,
    "projectionWorsens": 0,
    "referenceDiffMax": 0.0000022457156957367275,
    "projectionError": 0.043577238917231816,
    "baselineError": 0.04660368706761517,
    "maxCertified": 0.0007935380221117789,
    "rawOvertol": 423,
    "maxRaw": 0.4824492122923095
  }
}
```

## Decision

Promising narrowly scoped vector glyphs, decals, circular/elliptic procedural cutouts, known analytic masks. The two-/three-uniform integrals are comparatively small formulas; exact corner classification can add several dot products and closest-point edge calculations. Native float precision can suffer overflow/cancellation for tiny widths and huge coordinates; require conservative numeric domain and fallback, shader comparisons, actual texture sampling and workload timing before any adoption. No general Godot SDF replacement, frame interpolation or motion-blur replacement. The no-worsening projection theorem is conditional on a *mathematically valid bracket*, not on a guessed SDF curvature. Actual shader rendering/visual quality/performance and source integration not tested.

Reproduce `node spatial.mjs` and `node shutter.mjs`; no dependencies. Research-only branch, no engine modifications.
