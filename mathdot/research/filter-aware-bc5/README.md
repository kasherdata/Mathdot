# Filter-aware BC5 normal-index refinement (research only)

**HOLD generic BC5 use and all engine/default changes.** A locked coherent-steep-normal cohort is promising for an explicitly authored offline opt-in experiment, not production approval. The small synthetic tests below do not certify any real game texture, GPU decoder, or runtime image.

## Scope and existing renderer

Mathdot at base commit `bab4c405f2c7017228a8f43d8b50daa6a7887f8b` already compresses RG textures with two BC4 unsigned passes into BC5. The Betsy-shaped baseline emulates integer RG8 source channels, independent min/max endpoint selection and its scalar bias/index formula. See [image_compress_betsy.cpp](https://github.com/kasherdata/Mathdot/blob/bab4c405f2c7017228a8f43d8b50daa6a7887f8b/modules/betsy/image_compress_betsy.cpp#L478-L483), [BC4 shader](https://github.com/kasherdata/Mathdot/blob/bab4c405f2c7017228a8f43d8b50daa6a7887f8b/modules/betsy/bc4.glsl#L47-L112), and [endpoint/bit output](https://github.com/kasherdata/Mathdot/blob/bab4c405f2c7017228a8f43d8b50daa6a7887f8b/modules/betsy/bc4.glsl#L132-L149). Forward+ maps sampled XY from UNORM to signed, reconstructs Z from the unit-sphere relation, then normalizes the tangent-space result ([scene_forward_clustered.glsl](https://github.com/kasherdata/Mathdot/blob/bab4c405f2c7017228a8f43d8b50daa6a7887f8b/servers/rendering/renderer_rd/shaders/forward_clustered/scene_forward_clustered.glsl#L1467-L1472)).

The fixture uses the ideal BC5 UNORM decoder and its actual 16-byte-per-4x4-block bit layout. It keeps every original 8-bit endpoint, reselects only the two three-bit indices per texel, and packs/unpacks all blocks for every evaluated candidate, with roundtrip and endpoint-preservation assertions. Also compares exact nearest independent scalar assignment for the same endpoints, and exact point-normal joint assignment over all 64 pairs. **Native-shaped CPU emulation is not a measured Betsy or hardware decode parity claim.** Actual GPU interpolation/precision and BC5 importer output need independent tests.

## Mathematical objective

For signed XY define
```
N(x,y) = normalize(x,y,sqrt(max(0,1-x*x-y*y)))
E(a,b) = 1-dot(a,b)
```
For a bilinear position, filter the four source/decoded XYs first, then apply N. The target is the uncompressed **RG8** texture sampled the same way, not an average of continuous authored 3D normals. This deliberately matches the relevant renderer reconstruction in an orthonormal tangent frame with normal-map depth 1.

Start with per-texel joint point angular optimum over 8x8 palette pairs. That is an important negative control: a point optimum does not determine a filtered optimum, especially because different XY pairs outside the unit disk can decode to the same horizon normal. Evidence below confirms the practical failure.

For each 2x2 bilinear cell hold in four positions (.25/.75 in each axis). Minimize the sampled objective

- sum of point E;
- lambda times sum of bilinear E;
- optional mu times half squared norm of the **normal difference residual** along the four horizontal/vertical edges between those four sample positions.

Two raster/reverse coordinate-descent sweeps, top eight pairs by point angular loss (plus incumbent), exact recomputation of affected queries. Every move strictly lowers its exact local objective; a full refresh after each sweep verifies nonincrease. This proves monotonicity for the finite chosen objective, not global optimality, out-of-sample dominance, or shading accuracy. The gradient term is a finite local proxy for movement-related normal changes. It is not actual temporal rendering.

Same BC5 bytes and shader decoder; no added runtime channel or per-fragment work. Standard angular-error optimization is prior art. This is a tested filter-aware finite discrete refinement and eligibility/validation policy, not a claim of new universal compression theory.

## Reproduce

Run `node fixture.mjs > rerun.json` with no dependencies. Fixed 16x16 synthetic RG8 maps, deterministic seeds. `results.json` is the minified actual V8 run; wall timings vary. No files or external resources read/written by the fixture itself; stdout only. Assertions check exact packed-index roundtrip, endpoints, finite sampled objective monotonicity, known negative controls and locked cohort gate. Each unseen query set has 1,024 random bilinear positions, 256 independent cross-BC-block seam positions, 256 independent short motion pairs, plus all 256 source texel centers.

Exploratory tuning: 24 ordinary maps, 8 families and 3 seeds; lambda .25/.5/1/2 (filter only), or lambda .5 with mu .25/.5/1/2 (gradient). Two methods selected for subsequent comparisons: filter lambda .5, gradient lambda .5/mu 1. These are not independent final evaluation. Broad held-out: 56 new maps (40 ordinary, 16 difficult added cases). Independent preliminary sample set used for the optional validation policy and distinct final query set. Then an exploratory source gate on another 56 maps identified further motion failures. Finally lock a more conservative policy **before generating another 56 maps**, 14 families / 4 distinct seeds each.

Locked source gate: at least 12 of 16 blocks have mean normal z < .65 and mean resultant length > .95. This measures coherent steep normals cheaply, not artistic semantics. Reject otherwise, leaving native-shaped bits identical. Among native, point joint and gradient-aware candidate (no filter-only variant after the exploratory motion failures), select smallest validation bilinear SSE only if point angular SSE and max are no worse, validation bilinear and seam angular SSE decrease by at least 2.5%, motion residual SSE decreases by at least 5%. Validation and final query seeds are different. Actual authored opt-in would additionally require owner/material review and texture addressing/normal depth constraints. No generic activation.

## Actual numerical outcomes (synthetic)

### Broad held-out, 56 textures

| Method | Point RMS deg | Bilinear RMS deg | Seam RMS deg | Motion residual RMS |
|---|---:|---:|---:|---:|
| Native-shaped independent | 3.977833 | 2.221108 | 2.197763 | .022584 |
| Exact same-endpoint scalar | 3.935679 | 2.213440 | 2.189008 | .022443 |
| Joint point-only | 3.024553 | 3.278285 | 3.121486 | .035705 |
| Filter-aware | 3.231751 | 2.228116 | 2.160059 | .025905 |
| Filter + gradient | 3.308645 | 2.153409 | 2.114077 | .022038 |
| Broad validation-selected | 3.940641 | 2.192306 | 2.172911 | .022544 |

Point-only worsened bilinear on 15, seams on 16 and motion on 24 textures despite exact point optimum. On the 16 difficult maps, point-only bilinear RMS went **2.887214 -> 5.349845 deg**. Gradient aggregate improved vs native but 5 point/4 bilinear/10 seams/21 motion regressions; broad validation chose nonnative 27/56 but still had 1 seam and 7 motion regressions on final queries (point/held 0). First source-gated exploratory cohort: 20 eligible, 14 selected, final 3 motion regressions, all filter-only; other metrics 0. These falsify generic deployment, not hidden failures.

### Locked new cohort, 56 textures

20 eligible (coherent steep families, including adversarial coherent block steps and mixed blocks); 12 selected, 44 preserved native. **Zero per-texture worsening on all four final metrics**, including 36 cheap source-gate rejects and 8 later validation rejects. This is a finite held-out observation only.

| Cohort | Point RMS | Bilinear RMS | Seam RMS | Motion RMS |
|---|---:|---:|---:|---:|
| All56 native | 3.678248 | 2.149808 | 2.145556 | .02078024 |
| All56 chosen | 3.648396 | 2.120500 | 2.135698 | .02057461 |
| Eligible20 native | 1.133874 | .805696 | .554530 | .00700255 |
| Eligible20 chosen | .820527 | .546544 | .435121 | .00502250 |
| Accepted12 native | 1.387114 | .982055 | .705108 | .00826841 |
| Accepted12 chosen | .950477 | .616743 | .547925 | .00535567 |

Eligible bilinear RMS reduced 32.2%, seam 21.5%, motion 28.3%; accepted bilinear 37.2%. Texture-wide benefit small because most maps deliberately stay native. No regressions observed on sampled final positions does not guarantee no unsampled regression. Timings on this actual fixture: mean source gate ~0.04 ms, eligible refinement ~70 ms per 16x16 texture in V8; not optimized native performance. Two sweeps with top8 require up to 57,600 affected bilinear evaluations per texture and gradient objective adds edge arithmetic. Large textures may be expensive; no extrapolated speed claim. Four-color texel scheduling could allow parallel disjoint cell updates but was not implemented.

## Remaining gates

- Actual GPU BC5/RGTC decoder and exact native compressor byte parity on AMD/NVIDIA; UNORM interpolation precision differences.
- Real texture corpus (including painted/uncompressed normals with 16-bit or float source), actual shader tangent frames/normal-map depth, trilinear and anisotropic sampling, mip chains, atlas/wrap edges, normal handedness, larger maps, image-space lighting and temporal comparisons. Fixture covers interior and cross-BC-block seams, not wrap/atlas boundary or temporal frame rendering.
- Real import-time cost vs native Betsy and other high-quality encoders; endpoints kept fixed and no stronger endpoint search baseline claimed.
- Explicit authored coherent-steep opt-in only if all gates pass; even then do not silently replace native textures. No engine or default changes in this branch.

## Primary references and provenance

- [Khronos EXT_texture_compression_rgtc, appendix](https://registry.khronos.org/OpenGL/extensions/EXT/EXT_texture_compression_rgtc.txt): BC4/BC5-compatible data layout, index interpolation and 4x4 blocks; [Vulkan compressed formats](https://docs.vulkan.org/spec/latest/appendices/compressedtex.html) refers RGTC to Khronos Data Format Specification.
- Jacob Munkberg, Tomas Akenine-Möller, Jacob Ström, *High Quality Normal Map Compression*, Graphics Hardware 2006 ([authors' paper](https://fileadmin.cs.lth.se/graphics/research/papers/normals2006/normals_tc.pdf), [research page](https://fileadmin.cs.lth.se/graphics/research/papers/normals2006/)): 3Dc normal map compression improvements.
- Jacob Munkberg, Ola Olsson, Jacob Ström, Tomas Akenine-Möller, *Tight Frame Normal Map Compression*, Graphics Hardware 2007 ([authors' paper](https://fileadmin.cs.lth.se/graphics/research/papers/2007/tightframe/shapenormal.pdf), [research page](https://fileadmin.cs.lth.se/graphics/research/papers/2007/tightframe/)): point angular deviation and normal quantization prior art. No claim of priority.
- Pinned Mathdot/Godot source links above define the actual reconstruction and native-shaped baseline. No third-party engine code or game assets copied. Independent synthetic-only implementation.
