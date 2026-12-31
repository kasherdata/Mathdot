# Original openwork ornament: layered depth impostors vs authored curve mesh LOD

**HOLD the layered impostor as a general quality-at-scale strategy; retain the strong ordinary curve-aware mesh LOD.** The actual 56-component virtual bronze lattice ornament is attractive and its low mesh preserves visible fine openwork at a fraction of actual triangles. Multi-view captures lose thin specular branches, disocclusion and depth transitions. Extra depth layers improve some coverage but matching storage to a higher-resolution single layer favors the latter for RGB; neither comes near low mesh. Applies to static known-source curved ornaments with many thin overlapping components and moving perspective/light. Not a universal dismissal of impostors for distant opaque objects, industrial flattened meshes, vegetation or clustered scene assets.

![Actual matched 256px perspective shadowed CPU render](results/comparison.jpg)

## Reproduce
```sh
c++ -O3 -std=c++17 -fPIC -shared tracer.cpp -o tracer.so
OPENBLAS_NUM_THREADS=1 python run.py
OPENBLAS_NUM_THREADS=1 python filtered_baseline.py
OPENBLAS_NUM_THREADS=1 python geometry_audit.py
```
Original virtual 3D artwork and independent miniature C++ BVH CPU mesh renderer, NumPy and Pillow. The full reference is actual constructed fine triangles with conventional GGX, moving directional self-shadow and synthetic environment, no measured real artifact or engine/GPU render. Initial source 8221e9a26645732f480b65f165527f04cc6f97bc; pilot revealed alpha was attenuated when inconsistent deeper views were rejected; strengthened opaque depth-resolved 33-step parallax search + same-premium-byte single-layer 192² archived af10253865d7c512078b4def9a45121642853c9b before full. Additional filtered and near-equal-byte control e4f18d750ed889870faace16a44928f09088c147, geometric audit 9b086a339f53fbb13f26f81c23b956027b76cb2c. No other engine source/asset. Related primary published techniques: [Nanite visibility buffer imposter course](https://advances.realtimerendering.com/s2021/Karis_Nanite_SIGGRAPH_Advances_2021_final.pdf), [QuadStream](https://research.nvidia.com/publication/2022-12_quadstream-quad-based-scene-streaming-architecture-novel-viewpoint-reconstruction), [Light-field probes](https://research.nvidia.com/sites/default/files/pubs/2017-02_Real-Time-Global-Illumination/light-field-probes-final.pdf). No claim that the general multi-view or tangent reconstruction idea is novel.

## Measured constructed meshes and actual packed atlas
All mesh tiers retain all authored component curves, with known 48/96/192 curve samples and 6/10/16 radial samples. Fine 304,256 triangles, 152,128 indexed vertices; mid 95,080/47,540; low **28,524/14,262**. Low has 90.625% fewer triangles; conservative native-shaped indexed byte accounting FP32 position12 + oct normal4 + component attribute2/vertex and 32-bit index triples gives 599,004 vs 6,389,376 bytes. Mid 1,996,680. This is a modeled packed geometry budget, not actual Godot serialization or FPS; 16-bit indices and native mesh compression may strengthen low mesh further. Sampled geometry correspondence at actual vertices is not exact (see audit).

25 octahedral capture grid directions (including seam duplicates retained/charged), actual first-hit and subsequent peeled finite surfaces. Tangent splats reconstruct only captured points and local tangent patch footprints, strict depth resolve, no inpainting. Actual packed 12 bytes/texel depth R16, RG16 oct normal, RGB8 base color, R8 roughness, uint16 component/empty ID. Max observed depth quantization error 1.6964e−5 virtual units. 
- 96²×1 and 48²×4, both 2,764,800 bytes. Actual occupied 96² first 81,982; 48² layers [20,467;20,467;13,880;13,880].
- 96²×4 and 192²×1, both 11,059,200 bytes. 96² layers [81,982;81,982;55,530;55,521], premium single 326,641.
- Independent ordinary 44²×1 580,800 bytes, 3.04% smaller than low mesh model; independent 96/192² bilinear-after-shading and 44/192 depth-search ordinary controls.
- Payload excludes mip chain, atlas gutter, descriptor and padding; includes every layer/empty texel and duplicates, no sparse compression. Geometric mesh budgets exclude material constants shared across curves.
Source-view shadow uses nearest existing atlas depth with a finite bias; dense/simplified meshes use own actual ray shadow. Additional no-shadow rows isolate geometry/lighting approximation. No external cast-to-ground shadow, wind/deformation, AA/temporal reconstruction or GPU draw timing claim.

## Actual image evidence
Three 256² target views with separately shaded 4 subpixels: matched perspective and moving direct-light axes at distances 3.8, 5.7, 9.2 virtual units (radius≤1.1). ROI display RGB RMS against fine reference and coverage IoU (soft intersection/union):

| Method | Close RMS / IoU | Mid RMS / IoU | Far RMS / IoU |
|---|---|---|---|
| Low curve mesh | .0410 / .9743 | .0512 / .9677 | .0333 / .9754 |
| Mid curve mesh | .0186 / .9920 | .0246 / .9912 | .0157 / .9927 |
| Ordinary 3-view billboard | .1533 / .6845 | .1428 / .6784 | .1077 / .6498 |
| Strong ordinary depth parallax | .1244 / .7175 | .1150 / .7304 | .0929 / .6505 |
| 96² first-layer splat | .1425 / .8385 | .1254 / .8319 | .0935 / .8463 |
| 48² four-layer equal bytes | .1599 / .4261 | .1459 / .8342 | .1267 / .8686 |
| 96² four-layer premium | .1414 / .9171 | .1263 / .8981 | .0903 / .9167 |
| 192² single equal premium bytes | .1066 / .8786 | .1054 / .8689 | .0729 / .8601 |

Low curve mesh remains recognizably crisp in first column compared to rightmost fine; even premium layered suffers radiance mismatch and lower-resolution sampling of fine tube cross-sections. Coarse layer close loses many samples because projected tangent footprint exceeds clamp: actual 3,436 refused close splats. This is an intentional cost/quality refusal, not a universal LDI incapacity. Strong ordinary depth march searches 33 target-ray intervals and confirms solved same-source texel/depth, not full exact scene visibility; ordinary nearest-sampled planar baseline separately challenged with bilinear-after-shading below.

### Heldout 16-frame 96² 4SPP perspective zoom and moving light
| Method | Mean RGB RMS | Coverage IoU | Motion residual RMS (difference-of-frame-errors) |
|---|---:|---:|---:|
| Low mesh | .04768 | .97414 | .01938 |
| Mid mesh | .01919 | .99182 | .00820 |
| Billboard | .11731 | .68546 | .06367 |
| Depth parallax | .10622 | .70610 | .04463 |
| Single splat | .11633 | .85689 | .04941 |
| Equal-byte four-layer | .13147 | .85241 | .05718 |
| Premium four-layer | .11804 | .90620 | .04965 |
| Premium single splat | .10101 | .87565 | .04266 |
| Geometry-guard hybrid | .04768 | .97414 | .01938 |

Independent near-equal-budget ordinary 44² atlas: bilinear separately relit .11394/.68105/.06280, 33-step parallax .11728/.78192/.05103. Independent high-memory premium 192² bilinear .11880/.68639/.06402, depth parallax .10825/.50817/.04346. Increased resolution of this discrete parallax search can narrow valid hits, so no general 192² quality claim. Ordinary nearest-view angular bilinear color cannot correct parallax/visibility. Strong premium splat helps RGB but at ~18.46× low mesh model bytes. No-shadow control still favors real low/medium curve mesh in all three cases. Actual standalone CPU times differ materially from GPU: close low mesh 1.195 s, fine 1.133 s, first-layer splat .952 s, premium .997 s, ordinary depth search 5.295 s; not a native win despite less triangles. Work counts in raw JSON.

## Mathematical guard, independent audit
For points p with norm≤R, target camera distance d>R and aligned screen rows B_t, capture rows B_s, focal length f, source/target centered projection difference:
```
norm(f*B_t*p/(d-V·p) - f*B_s*p/d)
 <= f * (R*norm(B_t-B_s)/(d-R) + R²/[d(d-R)])
```
Subtract and add f*B_s*p/(d-V·p), triangle inequality and positive denominator. Real-arithmetic position bound only, not visibility/texture filtering/glint/shadow/occlusion. Actual audit 30,000 points (15,000 actual fine mesh vertex positions + 15,000 independent radius-ball points) × 48 source views =1,440,000 comparisons; zero observed exceeding (max ratio .89107). Actual center-projection bound too large for half-pixel billboard gate. Layer fallback heuristic additionally requires projected texel scale, multi-source support consensus and no clamped oversized tangent splats; cannot certify unseen regions. All 16 frames refuse both impostor classes and retain low mesh exactly. 
Independent actual parameter-space mesh sampling: fine-to-low corresponding sampled vertex RMS .003578, worst .042815; 84,000 random parameter rows RMS .003313 worst .038292; centerline max .003496. Fine-to-mid .001774 RMS, max .027345; random .001402 RMS max .024376; centerline .0009084. Different radial ring frames can rotate parameter correspondence and are explicitly adverse; these are samples, not exact global Hausdorff, welding or rigging proof. 
Conclusion: for known curved static detail, preserve authored feature curves via parameter-aware geometry tessellation rather than generic impostor. Choose adjustable high/low mesh LOD by actual visual tests (angular glints and thin holes); native capture/simplification baseline, material texture filtering, motion and actual backend repeated-instance/frame-time/cast-shadow test still required. Do not claim 90.625% FPS or arbitrary model simplification. No PC, no main or engine edits.
