# Original gold-inlaid steel: result
**HOLD the proposed generic projected geometry LOD.** Optional authored microgeometry is visibly attractive, but fine inlay is exactly where projection-only control fails. This is an original virtual ornament and a CPU miniature geometry/PBR benchmark, not a native engine render, hardware timing or measured physical metal. Applies to explicitly authored narrow engraved/embossed channels, sharp reflective material transitions and movable close/grazing lighting. Ordinary high-resolution baked normal PBR already produces much of the aesthetic; actual displacement and direct groove shadows matter most at grazing and macro views. Do not use the results to justify replacing all normal maps.

![Matched 256px views](results/close-comparison.jpg)

## Reproduction and source
```sh
c++ -O3 -std=c++17 -fPIC -shared tracer.cpp -o tracer.so
OPENBLAS_NUM_THREADS=1 python render.py
```
Source first 17d372b334d051a764f8e77e5b654708603cdad8. Python NumPy, Pillow. Derivative/shading details modeled by original CPU ray tracer from own prior flaking research; same ordinary GGX and studio environment for all modes. Strong heightfield marches 384 steps and bisects along the rays; no claim about native POM or exact GPU shading. Fine 512² triangle mesh itself is the discrete authored reference; no measured BRDF, path-traced optics or continuum proof. Low and mid resolution alter outer discretized border; silhouette metric includes that adverse effect, so no claim that all native silhouette-preserving simplifiers would fail. No native asset compression or textures tested.

## Actual CPU comparisons
Display-space RMS over union-covered pixels (linear lighting tone-mapped and sRGB encoded before metric); 256² four separately shaded subpixels. Fine reference is mode 5:

| View | Flat PBR | Baked normal PBR | Strong heightfield + shadow | Mid mesh + fine baked normal |
|---|---:|---:|---:|---:|
| Front | .09299 | .03709 | .02668 | .04148 |
| Grazing close | .11142 | .09586 | .03427 | .05680 |
| Macro groove | .10754 | .06452 | .03442 | .04952 |

The actual normal map reduces front display error ~60%; geometry and microshadow contribute primarily depth/position and glint fidelity. Strong top heightfield is best RGB approximation in all three views, but grazing coverage RMS .29550 vs mid mesh .04274 and normal .11866; ordinary strong heightfield solid-column edge is not a valid general silhouette model. Macro image has zero silhouette discrepancy in all tiers (interior camera) and a real material/highlight difference. Mid mesh preserves geometry better in silhouette than normal PBR, but top-map reconstruction, phase and shadows still lose light details. Actual hard direct microshadow and high-frequency GGX glint emphasis intentionally stress these tiers; screen-space filtering after shading or robust NDF may alter tradeoff and need independent comparison.

## Calculated geometry and empirical LOD
96² macro 17,614, 256² mid 128,398, 512² fine 517,304 triangles (calculated/actual constructed mesh counts, not GPU work or speed). Nested diagonal PL mid vs fine height difference max .01185657 virtual units measured on shared rectangular nodal grid; since both are PL on the nested mesh, max vertex difference bounds whole common rectangular domain in real arithmetic (excluding differing outer polygon boundaries and FP rounding). Macro vs fine bound .0120391 from nominal height and known concave macro interpolation error. Both roughly the full groove depth .012: half-grid can miss narrow valleys. Orthographic projected vertical shift h*cos(e)*pixels/world; texture-coordinate shift risk increases at shallow view angles. Light directional displacement h*|Lxy|/Lz adds potential shadow extent. The implemented score uses h*(1/sin(e)+max light ratio)*pixels/world as a conservative geometry-shaped ranking, not a bound on radiometric error, BRDF, occlusion identity, slope, normal map filtering or every native mesh boundary.

18 explicit train camera/light states (3 elevations × 3 spans × 2 phases), 30 independently ordered heldout states in two zoom/light paths with abrupt change, 96² four independently shaded samples each. Both lower tiers compared with actual fine reference. Gate: union-covered display RMS≤.03, p99≤.13 and coverage RMS≤.07. **Neither normal nor mid geometry passes even one of 18 train and 30 heldout states**. Best heldout normal RMS .036256 and p99 .151969, mid .040473 and p99 .182136 (may be different rows). Therefore all 3 calibrated score families and all hysteresis settings choose fine for all 30 heldout frames. No reduced triangle cost or visible-quality win.
- Distance score at threshold .2099: 16 normal + 2 mid + 12 fine, 18 violations, mean ROI RMS .0399, mean display motion residual .0123.
- Screen score .0828: 8 normal + 22 fine, 8 violations, mean ROI RMS .0135, motion residual .0045.
- Shift+shadow score .5324: 8 normal + 22 fine, 8 violations, mean ROI RMS .0131, motion residual .0044. Matching violation count and slightly lower error at same work is not enough (all accepted lower tiers violate).
- All-normal path mean ROI RMS .0682 and motion residual .0308. Relaxing quality to obtain a result was rejected. All 150 score thresholds/motion tradeoffs archived.

Actual CPU standalone full reference .773–1.018s/view, macro+normal .229–.347s, mid .711–1.001s, heightfield 7.409–9.510s; these are not engine/GPU costs. 64 independent camera ray audit: 43 BVH/brute shared hits, no mismatch or delta, 43 shared 384/768 height rays no mismatch, max ray-distance difference 7.497e−8; not a continuum coverage or 384-step guarantee.

## Future acceptance
Artist-facing actual authored inlay as an optional close-up LOD material asset (normal map default, possible geometry hero tier). Use feature-adaptive curve/profile triangulation or mesh simplification with a fixed boundary and screen-space multiple view/light error rather than uniform decimation. Compare actual strong high-res normal map with proper NDF filtering, standard POM, and original fine authored geometry. Avoid hiding glints or material transition changes in global averages. Use native close-up/grazing/motion, many jewelry pieces/weapon/hall instances, AA/TAA/FSR and both backends. No PC, no engine edits, no main changes. 
