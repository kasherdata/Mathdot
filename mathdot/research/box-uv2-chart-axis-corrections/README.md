# BoxMesh UV2 two independent axis corrections (actual native arrays)

Research-only at Mathdot 80acbce3de5f80060be41e9946275293a84d410a. Actual native official Godot 4.8.stable.official.6b1d9928d BoxMesh UV2 arrays and native ArrayMesh narrow UV2 roundtrip. No actual baked lightmap, GPU frame, matched Mathdot executable, game assets, PC or engine changes. Separate direct source defects discovered during Prism metric screen; unlike Prism's alternative atlas designs, these preserve exact existing chart rectangles/hint and require no general unwrap or increased pixel budget.

## Direct source and valid parameters

Pin `scene/resources/3d/primitive_meshes.cpp` current `5e3aedf01f57c30fd5cd91a3214910a3b3787f64`, upstream `37e424e4e294432c097eb4733cea41f558759c3d`: entire BoxMesh block 702–971 byte-identical current/upstream official. Source uses layout of front/back and left/right in first two rows, top/bottom in third; pixel hint 702–715 and UV2 width/depth/height extents 735–745. `doc/classes/BoxMesh.xml` blob `7a005329563c7615ddb66cc33f06747112dd2493` lines7–9 describes BoxMesh UV1 textures and recommends subdivisions for UV jitter, and lines18–28 exposes independent width/height/depth subdivisions. Only UV2 lightmap charts here, not UV1 or texture jitter. `PrimitiveMesh.add_uv2` and `uv2_padding` documented at doc/classes/PrimitiveMesh.xml 45–46,58–59. Current native texel-size default .2, 2px seam setting.

### A. Wrong front/back row normalization for differing subdivisions

At lines778–781 loops j=0..subdivide_h+1 (physical Y rows), but defines v2=j/(subdivide_w+1.0). UV2 V uses v2·height_v for both front and back (795,805). Correct normalized row parameter depends on H subdivisions, not W. Existing UV1 uses the correct height denominator and current geometry correct. Other side loops use correct dimensions.

Actual front/back UV2 chart V extent is intended height times (subdivide_h+1)/(subdivide_w+1). Ratio>1 stretches into other face charts, possibly outside [0,1]; ratio<1 wastes vertical density, no overlap necessarily. This is not optional atlas packing preference. Native cubic (1,1,1), W subdivisions0,H3,D1: currently front/back UV rectangles physically overlap65px², and front/top and back/top each overlap25px² at exact native hint14×21. Four UV2 vertices out of range. Each planar face UV map affine grid covers its entire assigned rectangle (all triangle orientation signs uniform per face; UV triangle area sum equals bounding rectangle area). This is actual shared positive-area texture-coordinate domain for different physical faces, **not mere AABB overlap heuristic**. Inside-hint overlap confirmed, not just out-of-bounds. Future bake may mix different surfaces; no baked pixel test executed.

### B. Wrong bottom UV2 axes in its rotated packing slot

At 904–940 top and bottom positions vary x with i, z with j. Intended bottom packed slot width d and height w (to fit beside top); source line931 uses u2*depth_h for x-driven u2 and v2*width_v for z-driven v2. Merely swapping axis scales without swapping UV coordinates distorts actual bottom surface metric by aspect ratio. For physical width w,depth d, directional densities relative to nominal p are d/w·p and w/d·p; anisotropy ratio approximately max(w/d,d/w)^2. Cube hides issue; skinny wide box exaggerates it.

Rotate chart coordinates by 90° while preserving orientation sign and the packed rectangle. One valid mapping (using existing chart offsets) is:
- U = width_h + padding_h + v2*depth_h
- V = 2(height_v+padding_v) + (1−u2)*width_v.
The swap with one flipped axis preserves determinant sign; source chart rectangle and neighboring margins unchanged. This affects only generated bottom UV2 and requires rebaking existing assets if adopted. Square bottom already metrically correct; can preserve legacy orientation when w=d rather than doing needless rotation.

## Native actual receipt (36 cases, independent correction controls)

Six positive sizes (1,1,1), (4,.25,1), (4,.25,.2), (1,4,1), (8,1,2), (2,1,8), each six subdivision triples W,H,D: [0,0,0],[0,3,1],[3,0,1],[1,5,2],[5,1,2],[3,3,3]. Actual native BoxMesh surface arrays/UV2/size hint. Three native ArrayMesh roundtrip candidates: front normalization only, bottom rotation only, both. Each keeps exact native hint and all submitted attributes except UV2 unchanged; actual native readback confirms.

Metric: from world tangent-plane coordinates of each nondegenerate triangle to UV2 multiplied by native hint width,height, compute singular values (directional px/m) and anisotropy ratio. Same method as Prism metric branch; no actual image/lighting score.

| Across 36 | Lowest density px/m | Highest density px/m | Max anisotropy | Overlap cases (pairs) | Out-of-range cases (vertices) |
|---|---:|---:|---:|---:|---:|
| Existing native |.2399998|98.24564|409.3572×|12 (32)|4 (32)|
| Front-only |.2399998|98.24564|409.3572×|0|0|
| Bottom-only |1.22807|20.00000|4.09357×|12 (32)|4 (32)|
| Both |4.799995|5.000009|1.023395×|0|0|

All 32 overlap pairs have positive area inside actual native hint, largest520px² (8×1×2, subdivisions0,3,1, front/back). Across native controls per-face triangle area sum differs from UV rectangle area by at most1.71e−13px² and per-face determinant signs uniform, proving rectangles occupied for these source-affine parameterizations. Bottom-only independently fixes distortion and leaves overlap unchanged; front-only independently removes overlap and leaves bottom metric error unchanged. With both, all chart bounds disjoint and UV2 in range; minimum measured seam clearance1.9199996px (native hint rounding to integer, not a new margin loss), no increase in hint area. Native best cube equal subdivisions is ~5px/m and anisotropy1.0000002 already, and corrected controls agree within native float noise. Native size4×.25×.2, equal subdivision0 exact hint24×28, bottom min .24/max98.25px/m, anisotropy409.36; after bottom rotation min4.8/max4.9123, ratio1.0234, like other existing faces. Actual native hint remains24×28.

Across all candidate readbacks, complete index arrays, all vertex coordinates, UV1, normals, tangents exactly equal to native, and same per-face UV2 orientation sign counts. Only selected UV2 face mappings change. No primitive mesh normals, topology, culling or geometry modified. Proven same chart packing occupancy/hint budget, not actual bake engine memory/timing.

## Narrow future implementation (not patched)

A: inside front/back generation use v2=float(j)/(subdivide_h+1.0); leave UV1, positions, and other faces untouched. Preserve exact existing result when h/w subdivision counts equal where feasible.
B: UV2 bottom rotate with v2 for slot U and 1−u2 for slot V (or equivalent orientation-preserving 90° choice). Preserve square case mapping if compatibility desired. Existing underlying 2px padding and hint unchanged. No xatlas invocation required. Existing baked UV2 resources must be rebaked; don't silently rewrite artist UVs or old lightmaps. Consider versioned primitive UV2 generation/opt-in per asset, or clear compatibility note. 
Future matched native test same 36 cases, verify UV2 seams/coverage/rendered bake using distinct face colors and directional light, identical bake settings and hint budgets, baseline cube equal-subdivision, one-hour bake not needed before source geometry acceptance but actual shading must be separately verified. Guard positive finite sizes, normal/bone/tangent unchanged; more pathological scales/UV2 quantization and actual lightmapping not exercised.

## Reproduce

`qa.gd` actual native BoxMesh and three ArrayMesh roundtrips, `analyze.py` UV metric and occupied rectangle bounds, `overlap-proof.py` checks actual positive-area chart intersections within hint and area consistency. Run:
- godot --headless --path . --script qa.gd > run.log
- python3 analyze.py run.log > native-summary.json
- python3 overlap-proof.py native-summary.json

All-case native-derived summary, representative actual arrays and aggregate included. Synthetic only. No engine/PC/main/shared files changed. Related separate `review/prism-lightmap-metric-atlas` branch for intrinsic geometry alternative with xatlas strong baseline.
