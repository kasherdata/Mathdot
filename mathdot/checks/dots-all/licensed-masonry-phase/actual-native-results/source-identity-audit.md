# Independent licensed source-phase PBR equivalence audit (source-only)

Pinned comparison commit 2210495ae6159d865a88c41d43f7a217feba7c42. Native run 53228649969 was compiling at assignment. No render viewed or measurement taken here. No visual pass implied; no threshold changes. Wall only: actual pinned preflight rejected roof, so unmodified roof is a negative control.

## Exact source receipts

- `modules/mathdot_dots_showcase/demo/source_phase_pbr.gdshader` blob cf98f905818f1b0fc29bc6487d0eccb38f7fa767 L18–47.
- `scene/resources/material.cpp` blob 36b9f8800e24eb5a8f5454c19b8f9591f261c207 L727–740 (sampler), L948–949 (color uniform/texture), L1013–1027 (roughness hint), L1075–80 (normal hint), L1111–17 (AO), L1378–1426 (native axis basis/coords), L1484–93 (sample), L1610/1666 (albedo), L1649–56 (optional force sRGB), L1668–1720 (metallic/specular/roughness), L1739–49 (normal), L1933–56 (AO), L3995–4065 (defaults).
- `scene/resources/material.h` blob 9287a7dc17b0ea57cbc4de4edf47612a02967548 L574,604–611,633 default per-pixel/backface cull/opaque/Burley/Schlick/no other affordances.
- `servers/rendering/renderer_rd/shaders/forward_clustered/scene_forward_clustered.glsl` blob 5eaa1e84add761eba8764fe8f1e913d3b71d8512 L445–503 view basis transforms, L1365–1397 geometric normal sampled after user fragment, L1502–08 RG normal decode and TBN conversion, L1738–46 roughness limiter.
- `servers/rendering/renderer_rd/storage_rd/material_storage.cpp` blob 05f9d8841ad3cca42a6566d535a2dff897c4f528 L992–1000 sRGB texture-view selection; L1004–1034 importer callback hints; L1096–1101 both normal hints same default texture.
- `servers/rendering/shader_types.cpp` blob 1ce3503c9b9a6ee6b923ee5a435136c689b6dd4e L141–146 fragment normal/tangent/binormal and normal map writable; L189 VIEW_MATRIX available.
- `modules/mathdot_dots_showcase/demo/showcase.gd` blob 9511bd6c4118f280c003a2968bb6e4c30f1d92f9 L24–38 identical ImageTexture maps loaded from disk and generated mips; L261–289 camera and sky/light state; L293–304 hero house center (0,0,-6), 8×7m.
- `modules/mathdot_dots_showcase/demo/source_phase_relief.gd` blob 0fc16349e64d1303f4eb665dfd1b59f42f6424e1, flat shell h=0, UV2.x actual offset EPS=0.002m, phase uniforms copied from material. 
- `modules/mathdot_dots_showcase/demo/licensed_masonry_showcase.gd` blob 620def7d4b2bbd17eadc477a10b958ca11d8fcd9, native identity duplicates material and subtracts n*EPS*scale from UV1 offset; six planar wall shell patches; fixed view/light sequence.
- `.github/workflows/dots-draw.yml` blob 529577e2dc103d463f7545c0af9136e7550151a6 L129–141 fixed flat identity gate.

## Findings

For this restricted rigid, axis-aligned flat wall fixture, source math is equivalent in exact arithmetic. Native vertex stage computes projected weights from abs(world normal), world-position scaled/offset then Y flipped, and tangent/binormal vectors from absolute normal components; custom fragment computes same weights, projections XY·wz, XZ·wy, (-Z,Y)·wx, tangent normalize((abs(n.y)+abs(n.z),0,-abs(n.x))), binormal normalize((0,abs(n.x)+abs(n.z),-abs(n.y))). Native basis goes through vertex model/view transform and normalization; custom uses uniform plane basis in fragment view coords. Native abs-normal convention even on negative-facing walls is deliberately matched, not corrected. Flat geometry in both controls is identical (including rim); native UV1 offset correction equals custom subtracting n·UV2.x before scale. Affine interpolation commutes in exact arithmetic, not necessarily float. Possible differences: native quantized vertex normals and basis interpolation vs exact uniform basis, UV2 float storage/phase offset and rounding, texture gradients/LOD from vertex-varying phase vs fragment affine arithmetic. Not a general equivalence claim for nonuniform or mirrored transforms.

Albedo and tint both use source_color, same actual texture RID and anisotropic repeat, no Force SRGB override or vertex tint in original. Roughness = red·factor, metallic=0 (native white default texture), specular=.5, normal RGB+scale and AO red UV1/ao_light_affect same. Native roughness hint is hint_roughness_r and normal hint hint_roughness_normal; custom roughness has no such hint and normal uses hint_normal. Source runtime selects same texture/sRGB view and both normal hints have same fallback; special roughness-link importer callbacks can differ for imported resources, but this fixture directly creates shared ImageTexture maps from files so likely no callback difference. Do not generalize. Forward+ reconstructs normal map Z from RG and applies same normal mapping. Fragment explicit base normal is captured before same normal-map lighting. Derivative-based roughness limiter may expose small differences, especially at grazing/14m.

Actual images can falsify: spatial shift of matching plaster pattern = phase mismatch; unchanged pigment with reversed bright/dark microedges = basis/normal mapping error; broad tonal/gamma change localized to patch = color, AO or BRDF mismatch; grazing high-frequency contrast change = derivative/mip/roughness difference. Compare unchanged pixels outside patch to catch sky/lighting state divergence. Normal capture cycles noon→low_sun→night at each camera whereas identity only low_sun and only five frames settle; sky QUALITY update/lighting history could differ even outside patch. A failure stays a failure under existing gate; no detail visual gain claim if identity fails.

## Calculated projected ROI support (not a rendered mask)

For fixed 960×540 camera, 50° vertical FOV, focal pixels f=270/tan(25°), rotation from camera target + normalized direction×distance, eye position in fixture source, project p by pixel x=480+f·dot(p-eye,right)/dot(p-eye,forward), y=270−f·dot(p-eye,up)/dot(p-eye,forward). Front-facing shell at z=-2.498m: x -3.48..-1.045,1.045..3.48 with y .015..2.785, above doorway x -1.045..1.045,y2.545..2.785; right-side shell x4.002,z -3.02..-8.98,y .015..2.785. Clip projected polygons to fixed central ROI x240–720, y135–405; exclude geometrically backfacing right wall if camera x<4.002. Ignore occlusion so these are approximate upper fractions, not measured visible pixels:

| View | Projected shell area in fixed ROI | Fraction |
|---|---:|---:|
| roof_14m | 4,081 px² | 3.15% |
| roof_close | 0 | 0% |
| wall_14m | 26,861 px² | 20.73% |
| wall_close | 115,936 px² | 89.46% |

Wall_close candidate front-right projected bbox approx (269,43)–(719,577); wall_14m front-left (370,221)–(445,331), front-right (518,224)–(622,356), right-side (650,219)–(707,354), with occluding props/manual geometry boundaries excluded. Treat roof_close as unchanged-scene negative control only; roof_14m p95 can hide severe shell mismatch because <5% ROI covered. Existing frozen threshold ROI mean≤2, p95≤6, p99≤15 remains exact. Supplement with masked actual target-wall code difference descriptive diagnostics and native-size full-image inspection; never relax or silently replace gate. Passing roof views alone does not validate shader. No proof of actual motion or speed from these still captures.
