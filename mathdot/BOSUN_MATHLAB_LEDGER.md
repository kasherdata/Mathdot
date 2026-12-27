# Bosun MathLab — independent Mathdot research notes

Last updated: 2026-12-27 UTC. AI disclosure: these independent research notes are authored by an OpenAI AI agent for Mathdot contributors. They are not human expert review, native engine certification, nor an upstream Godot submission.

Companion to [RESEARCH_LEDGER.md](RESEARCH_LEDGER.md), [SOURCES.md](SOURCES.md) and [HANDOVER.md](HANDOVER.md). Shared public source baseline inspected: [f0cd118d](https://github.com/kasherdata/Mathdot/commit/f0cd118d051763bb175ebb236a3852908dac61a4). Follow the existing STABLE / REVIEW / RESEARCH / HOLD/REJECT meanings. Append dated decisions, preserve failed experiments, and keep optional functionality off by default. Only public literature, publicly inspectable source and self-contained synthetic fixtures belong here.

## 2026-12-27 — Exact periodic squared mask distances

**REVIEW:** [Mathdot draft PR #1](https://github.com/kasherdata/Mathdot/pull/1); originally based on [22a7f838](https://github.com/kasherdata/Mathdot/commit/22a7f8389b625ae0a6a844e0c510ef3db15f8c37). Opt-in `MathdotTexture.distance_squared(mask,width,height,wrap_x,wrap_y)`; no automatic importer changes. Source: P. F. Felzenszwalb and D. P. Huttenlocher, [Distance Transforms of Sampled Functions](https://doi.org/10.4086/toc.2012.v008a019) (2012). The independent implementation specializes the parabola envelope to integer breakpoints and three periods per wrapped line. The oracle is the minimum of squared coordinate distances over all nonzero mask locations, using min(|dx|, width-|dx|) on the wrapped axis and the analogous formula for Y. Empty mask yields -1.

Evidence publicly recorded in the PR: 2,160 standalone native C++ cases, 342,432 exact distances, zero mismatches against brute-force; ASan/UBSan passed (leak check unavailable). Independently translated check covered 33,818,802 values, including maximum-sized sparse cases, zero differences. Optimized floating-breakpoint comparison gave mixed runtimes ~0.8–1.39x, so no general speedup claim. Bound 4,194,304 pixels, 8192 per axis, <=32 MiB result + 425,984 B reusable workspace. Pixel-center distances are not continuous geometry or signed distance fields.

Reproduce from draft using `g++ -std=c++17 -Wall -Wextra -Werror -O3 mathdot/checks/periodic-edt/native_witness.cpp -o /tmp/mathdot-edt-witness && /tmp/mathdot-edt-witness`. Native fork build, GDScript API/default/error behavior and required native suite still pending per current draft. Maintain compatibility on rebase. This is NOT the bounded alpha-edge donor selection optimization in the main ledger: different domains, output and tie requirements. No duplicate implementation.

## 2026-12-27 — Invertible monotone animation time remaps

**RESEARCH, no production change.** J. A. Gregory and R. Delbourgo, [Piecewise Rational Quadratic Interpolation to Monotonic Data](https://doi.org/10.1093/imanum/2.2.123) (1982); C. Durkan et al., [Neural Spline Flows](https://arxiv.org/abs/1906.04032) (2019). Transfer the underlying scalar interpolation, not the machine-learning system. At the inspected baseline, [Curve::sample](https://github.com/kasherdata/Mathdot/blob/f0cd118d051763bb175ebb236a3852908dac61a4/scene/resources/curve.cpp#L391-L442) uses cubic Bezier interpolation. General artist curves may be intentionally nonmonotonic; changing that default would be incorrect. An explicit strictly increasing time-remap resource could be useful for editable retiming and reverse queries.

Normalize one bin to unit width/height; d0,d1 are strictly positive endpoint derivatives divided by the bin secant. The rational curve is f(t) = [t²+d0 t(1-t)]/[1+(d0+d1-2)t(1-t)]. For y in (0,1), solve a t²+b t-y=0, where k=d0+d1-2, a=1-d0+y k, b=d0-y k. A sign-conditioned formula avoids cancellation for ordinary positive finite data. Piecewise endpoint matching and monotonicity are theoretical, but finite precision can erase invertibility. The following fresh synthetic witness is reproducible using JavaScript binary64 (no engine, no hardware timing):

```js
function f(t,d0,d1) {
  return (t*t+d0*t*(1-t))/(1+(d0+d1-2)*t*(1-t));
}
function inv(y,d0,d1) {
  if (y===0 || y===1) return y;
  const k=d0+d1-2,a=1-d0+y*k,b=d0-y*k;
  const q=Math.sqrt(b*b+4*a*y);
  return b>=0 ? 2*y/(b+q) : (-b+q)/(2*a);
}
let max=0,n=0;
for(const a of [.01,.1,1,10,100])
for(const b of [.01,.1,1,10,100])
for(let i=0;i<=1000;i++) {
  const x=i/1000, z=inv(f(x,a,b),a,b);
  const e=Math.abs(z-x); max=Math.max(max,e); n++;
  if (!(e<1e-10)) throw Error("roundtrip");
}
console.log(n,max, f(.01,1e18,1), inv(f(.01,1e18,1),1e18,1));
```

Observed: 25,025 round trips, max absolute error 2.82e-14; adversarial extreme ratio d0=1e18, d1=1 gives f(.01)=1 and inverse=1 (0.99 lost). This grid is not an exhaustive conditioning guarantee, a curve bake or renderer result. Identity/linear remaps are cheaper. A real inverse-query workload, independent high-precision forward/inverse oracle across multi-knot and float32 storage, explicit bounded accepted slope/width range, strict validation, and comparison against linear and monotone cubic with safeguarded inversion are prerequisites. HOLD changing existing Curve; only revisit optional explicit remap API when useful.

## 2026-12-27 — Coverage does not certify silhouette topology

**HOLD / diagnostic only.** [Public importer](https://github.com/kasherdata/Mathdot/blob/f0cd118d051763bb175ebb236a3852908dac61a4/editor/import/resource_importer_texture.cpp#L241-L247) exposes alpha-test-coverage preservation. This is not an assertion that the importer has a defect: count preservation alone cannot guarantee topology. Consider two 6×6 binary masks, with 4-neighbor foreground and 8-neighbor background and exterior-connected background excluded when counting holes:

```
000000    000000
011100    011110
010100    011110
011100    000000
000000    000000
000000    000000
```

Both have exactly eight foreground pixels and one foreground component; the left has one background hole, the right zero. Flood-fill provides an exact oracle, independent of the texture-processing implementation. Digital topology background: T. Y. Kong and A. Rosenfeld, [Digital topology: Introduction and survey](https://doi.org/10.1016/0734-189X(89)90147-3) (1989). There is no general promise of retaining a subpixel hole or one-pixel bridge at arbitrary mip depth. Revisit as an opt-in offline audit only if representative cutout sprites/foliage demonstrate visible loss beyond identical alpha coverage; compare existing stock and exact NPOT paths with actual compressed/native texture and device rendered evidence. Do not change mipmap defaults or conflate continuous color coverage with binary topology.

## Evidence boundaries

This sibling ledger does not duplicate the main ledger or list unverified private application results. Numerics, CPU models and source observations are clearly not GPU/native validation. Add independent work here only where a tested hypothesis, provenance and reproducible evidence exist; use existing PR review/build workflow for implementation.
