# PrismMesh UV2 intrinsic metric / equal-budget fixed-layout atlas

Research only at Mathdot 80acbce3de5f80060be41e9946275293a84d410a. Actual official native Godot 4.8.stable.official.6b1d9928d PrismMesh UV2 arrays and lightmap hint, native ArrayMesh candidate roundtrips, **actual native xatlas lightmap_unwrap** comparator. No matched Mathdot build, rendered/baked lightmap, world transform scale beyond identity, GPU, PC, game assets, production change. This is a texel-density/UV2 layout quality study, not proof a specific baked image is defective.

## Source and physical geometry

Pinned `scene/resources/3d/primitive_meshes.cpp` current blob `5e3aedf01f57c30fd5cd91a3214910a3b3787f64`, upstream `37e424e4e294432c097eb4733cea41f558759c3d`: entire PrismMesh block lines1596–1878 byte-identical. At 1602 source comment says left_to_right does not affect surface area. It does. For width w, height h, depth d and upper ridge fraction L:
- left slant s_L=hypot(h,w L), right s_R=hypot(h,w(1−L));
- surface area w·h+d(w+s_L+s_R). Native triangle geometry sums match formula ≤2.85e−14 in tested finite geometry.
- Yet current lightmap size hint length = (2h+d)/texel_size + padding (1605–1609), implicitly treating slant heights as h. Current UV2 side chart V likewise uses h via height_v (1630–1633,1785,1795), and front/back UV2 u=width_h*u2*scale omits ridge X offset (1697,1707). Thus triangular charts are sheared in UV metric away from their physical apex and slanted faces compressed in one direction. Source normal and actual triangle geometry are not the subject.
- Native generator exposed L range −2..2 (1894) and supports arbitrary ordinary positive size, tested L=−1,0,.5,1,2. Docs PrismMesh.xml `70da44374828bb2a345b294a4a491abcc2f24f2f` lines12–16 describe upper-edge displacement. Source set_left_to_right 1901–1907 requests mesh update but doesn't update hint (current hint independent of L).
- `doc/classes/PrimitiveMesh.xml` `fc4f52d7d72566180a7ea694ff1132f491eea7f4` 45–46 explains UV2 for lightmapping; 58–59 padding in pixels. `doc/classes/ProjectSettings.xml` `7ab869cd5fbdb6995df4cb1747de062149c79f80` 3229–3230 default primitive lightmap texel size .2m, used for hint. Native fixture explicitly sets .2, padding2 px.
- `scene/3d/lightmap_gi.cpp` `7a4f4e4427e91fe84bb7bda37b6b2044e75281bb` lines1125–1142 uses mesh hint multiplied by bake settings to allocate UV2 render size. Actual final atlas packing/scaling may differ; work proxy here hint width×height only, not actual GPU memory or bake time.

## Quantifying metric versus strong existing baseline

Native 60 prisms: six sizes (1,1,1), (4,.25,1), (4,.25,.2), (1,4,1), (8,1,2), (2,1,8), five L, subdivisions0 or3 on all axes. Six additional native BoxMesh controls. For each nondegenerate actual triangle, form a 2D orthonormal tangent-plane basis and map its two geometric edges to UV2 edges multiplied by native hint pixel dimensions. This affine Jacobian J has singular values σ_min,σ_max (directional pixels/m). Ratio = anisotropy, 1 ideal isotropic. True local flat face metric; not perceived lighting error. Stable σ_min=|det J|/σ_max avoids subtraction instability. Actual native planar surface area agrees formula. Box cube control density5 and anisotropy≤1.000001; rectangular BoxMesh bottom control has separate direct UV2 issue (source931), not a valid clean control for all aspects and not corrected here.

Four compared paths: existing native mesh; native actual ArrayMesh custom exact metric layout; native custom equal-or-smaller hint area layout; **actual Godot native ArrayMesh.lightmap_unwrap with xatlas, identity transform, same .2 texel size**, all60 succeeded. Existing xatlas is strong baseline, not a new technique.

| Across 60 prisms | Lowest directional density (px/m) | Highest density | Worst anisotropy | Mean hint area ratio vs legacy | Worst hint area ratio |
|---|---:|---:|---:|---:|---:|
| Existing native | .147884 | 160.1504 | 1065.385× | 1 |1 |
| Exact projected layout |4.99987|5.00013|1.000049×|3.6915×|14.4815×|
| Same-budget isotropic layout |.975578|4.96566|1.000071×|.98588×|1×|
| Native xatlas |4.94031|25.00007|4.79897×|1.82093×|3.5×|

Same-budget candidate improves each prism's worst direction (paired min relative +1.44%, median3.186×, max8.882×). It does not preserve maximum directional density; trade off oversampling/unbalanced density for isotropy. Hint area ≤ native on all60. Exact layout reaches requested metric but only ≤ xatlas hint area in12/60, median1.387× xatlas area, worst4.138×. Therefore xatlas is generally the better existing starting point for target resolution. **Do not replace all native UV2 defaults**. Exact layout interest is deterministic fixed chart identities and exact isotropy, or same-budget specialist when avoiding general unwrap/remapping. No timing measured.

Example w4,h.25,d1,L=.5, subdiv0 native hint29×13 (377 texels), worst .59305px/m, front anisotropy68.45, slant ~.5972px/m; exact29×32 (928), 5 px/m; same budget18×20 (360), 2.78267px/m isotropic, xatlas30×26 (780), ~5–20 px/m. For extreme allowed L=2 same original29×13, worst .1503 vs max160.15, exact49×72 and same-budget16×23 with1.3065 px/m. These are actual native arrays/hints with geometric pixel metric analysis, not lit frames.

## Candidate design and compatibility

Use existing chart pattern, not arbitrary new chart packing. Extent of triangular axial projection W_f = w(max(1,L)−min(0,L)), with actual x_min/x_max including apex. For front/back, UV2 is physical x projection (mirror for back) and vertical height h. For slanted side rectangular chart, longitudinal canonical y fraction mapped into physical slant length s_R or s_L; across-depth U uses true d. Bottom chart true w×d. Row heights s_R and s_L, third bottom depth d. First two rows put front/back and corresponding slant side next to each other; bottom alone. Keeps orientation signs and chart roles. Padding P=2 pixels. Content world width A=W_f+d; height B=s_R+s_L+d.
- At target scale k=1/.2=5 px/m, dimensions ceil(k A+2P), ceil(k B+3P), actual positions in pixel units divided by integer dimensions; exact isotropic metric despite integer rounding.
- Fixed budget S=current native hint W×H. Find largest k≤5 with ceil(kA+2P)·ceil(kB+3P)≤S by monotonic binary search (positive finite sizes). Continuous resource relation is quadratic, but integer ceil must be checked. Keep fixed 2px seams, not scale padding silently. Refuse budget too small to accommodate nondegenerate chart and fixed padding; these fixtures all valid.
- Native roundtrip preserves complete index arrays, vertex positions and UV1 exactly. Native normal re-pack max component delta6.47e-5 (not intended change); tangent values unchanged. Candidate UV2 orientation signs identical per face, no triangle geometry change. All coordinates within [0,1]. Pairwise chart-bound rectangles disjoint in current and both custom layouts; custom near-exact 2px clearance (float error <3e-6px), current min1.8947px due hint rounding. xatlas chart AABB rectangles overlap in four cases, **not evidence actual polygon charts overlap**; no xatlas correctness finding. Existing xatlas generally strong.
- Changing UV2 and hint requires rebaking prior lightmaps. Keep current UV1/artist texture behavior, consider explicitly versioned/opt-in generated UV2, update hint whenever L changes, no silent asset migration. Positive bounded finite sizes only, world nonuniform scaling and actual bake downsampling require separate validation.

## Reproduce

`qa.gd` actual native meshes, exact and budget custom ArrayMesh UV2, native xatlas and Box controls. `analyze.py` computes per-triangle metric and chart bounds. Run in disposable headless project:
- godot --headless --path . --script qa.gd > run.log
- python3 analyze.py run.log

Native-derived all-case summary and aggregate included, representative raw actual arrays for three prism cases; entire synthetic data regenerated (no external assets). Future actual matched bake should compare native current, xatlas and budget/exact layout at same lighting/texel constraints, packed page size, bleed and image error, and benchmark UV generation/unwrap cost. No GPU or actual bake here. BoxMesh bottom and differing-subdivision UV2 issues are separate direct candidates.
