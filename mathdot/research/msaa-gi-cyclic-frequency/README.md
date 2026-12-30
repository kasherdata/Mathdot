# MSAA GI resolve: exact cyclic equality-count reduction

**Review only, actual GPU performance HOLD.** Parent snapshot `80acbce3de5f80060be41e9946275293a84d410a`. Same sample selection, depth and associated normal/roughness and VoxelGI IDs; no engine or default change. Separately, source contains an 8× sample-selection policy inconsistency worth visual investigation; explicitly **not** corrected in this optimization.

## Source and scope
* [effects/resolve.glsl 84–184](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/shaders/effects/resolve.glsl#L84-L184), blob 020f4e80cdff9f12519dd208cc0a38d5739968ed. 4× and 8× MSAA read all sample depths, tally equality to all depths, select index, then refetch selected depth and associated normal/roughness (and VoxelGI IDs when enabled, L221–226). 2× selects greater reverse-Z depth and is unchanged. Disabled generic branch uses least frequency with near-equality; this is not the live baseline. Live path exact floating equality.
* [Forward+ renderer call L2353](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/forward_clustered/render_forward_clustered.cpp#L2353), blob c81df527047daf392f6e786eddb7ea2c8e8ea76e. Sample-count table L1918 1/2/4/8 and C++ enums only disabled/2×/4×/8× ([rendering_server_enums.h L543–547](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/rendering_server_enums.h#L543-L547)). 16× dead load branch does not imply supported 16× resolve; no claims there. Actual depth format preferences D32_SFLOAT_S8_UINT or D24_UNORM_S8_UINT depending storage, support ([render_scene_buffers_rd.cpp L812–822](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/storage_rd/render_scene_buffers_rd.cpp#L812-L822), blob cb04f3331f951e0e781725ea5c4fcde85a0eae8e). The proof operates on represented sampled depth, not exact world depth or 24-bit integer identity.
* [resolve.cpp](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/effects/resolve.cpp), blob 1c218b10dde12219543b3e38a325e56bd2467249, compute GI variants; mobile raster resolve path only averages depth ([resolve_raster.glsl](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/shaders/effects/resolve_raster.glsl), blob e3d77f562341dbe2a7072790e1bfce455138857f); no change to averaged-depth compute or raster paths. Public context: [Godot 3D antialiasing docs](https://docs.godotengine.org/en/latest/tutorials/3d/3d_antialiasing.html), MSAA coverage not general high-frequency shading aliasing, 8× higher cost.

## Mathematical reduction

For N represented samples x_i, native computes f_i=Σ_j [x_i==x_j]. Ordered equality is symmetric even for NaNs (false in both directions); signed zeros compare equal. Let E_d(i)=[x_i==x_{i+d mod N}] on cyclic index order. For N even,

    f_i = [x_i==x_i] + Σ_(d=1..N/2−1)(E_d(i)+E_d(i−d)) + E_(N/2)(i).

Opposite offset N/2 computed once per opposite pair and used twice. Each distinct unordered pair appears exactly once; adds only small integer values represented exactly by float. No approximate depth thresholds or changes to index/tie logic. Keep self comparison instead of assuming valid finite depth so NaN count semantics remain intact under ordered equality; compiler/driver nonfinite execution still must be checked. Source snippets `candidate4.glsl.txt`, `candidate8.glsl.txt` use original depth vectors, explicit swizzles, no dynamically indexed arrays. They replace only frequency construction; keep index selection, final refetch and all other source exactly unchanged. This is cyclic graph degree calculation, not finite-precision subtraction or depth sorting.

| Sample count | native equality lanes | unique incl self | candidate decrease |
|---|---:|---:|---:|
| 4× |16|10|37.5% |
| 8× |64|36|43.75% |

Repeated depth texture fetches and associated textures **unchanged**. No buffer cost, but swizzles/constructors and register live ranges may cost. Arbitrary uniform branch fast-path not included; promising only where entire waves have same depth across samples and must be profiled. Speculative self=1 or replacing final dynamic fetch by indexed register select also not included (nonfinite parity or added register pressure).

## CPU model

`node witness.mjs`: direct native ordered equality frequency baseline; independent cyclic counter and precise GLSL swizzle mapping. Enumerate restricted-growth strings (all equality partitions, so arbitrary finite sample value ordering doesn't matter for 4×/8×). Bell(4)=15, Bell(8)=4140. Also all nonempty NaN placement masks on each partition (225 + 1,055,700), plus 100,000 randomized arrays per sample count including exact F32 values, repeated values, signed zero, infinities, NaNs and depth24 endpoints. Across **1,260,080** inputs zero frequency, GLSL vector mapping, index or all-equal fast-path inconsistencies. This is host evidence, not actual MSAA texture sampling/device output.

## Offline compiler

`python3 compile.py` from repo (requires libshaderc.so.1) reads only the exact pinned source blob and inserts snippets in-memory. Actual cloud compilation completed at optimization levels 0 and 2, GI and GI+Voxel variants. Raw receipt `compile-results.json`. Static optimized SPIR-V totals over **both** 4×/8× branches:

| opcode | native | ring |
|---|---:|---:|
| ordered F equality instructions (lanes) |20 (80)|12 (46)|
| select instructions |39|31|
| FAdd instructions |17|17|
| vector shuffle instructions |1|5|
| image fetch instructions |10|10|
| module bytes |5660|5960|

Voxel variant same equality/add/select/shuffle reduction, image fetch 11 unchanged, bytes 6080→6380. Counts are not GPU ALU instruction counts; vector shuffle may scalarize or fold, backend may optimize legacy symmetry anyway. Branches not both executed for one pixel. Actual GPU timings required; a memory-limited resolve may show little improvement. No PC used.

## Separate source anomaly: 8× selection policy

Live 4× selects first minimum frequency. Live 8× finds the first internal minimum in each group of four, then L183 calls `mix(best_index0, best_index1, min_f0 < min_f1)`. [Khronos GLSL spec 4.60 §8, mix](https://registry.khronos.org/OpenGL/specs/gl/GLSLangSpec.4.60.pdf#page=169): bool false selects first, true selects second. Therefore when the group minima differ, native selects the group with **larger** minimum, not smaller. Ties select first group. Disabled generic branch L212–217 uses least frequency, but 2× is a nearest-depth special case, and 8× behavior may have a separate intended quality policy. Do not infer visual correctness from a comment alone.

Exhaustive finite equality partitions: 2,030/4,140 (49.0%, unweighted over abstract partitions, **not scene incidence**) choose a non-global-min-frequency sample; maximum frequency excess 6. Example seven samples at .2 and one at .8: native chooses .2 regardless of which group singleton belongs to, whereas global-min policy chooses .8. Depending on actual camera reverse-Z, foreground and background may be reversed by which depth is rare, so no blanket visual recommendation. This could suppress thin geometry in GI/SSR/SSAO edge inputs or could avoid isolated coverage artifacts; only empirical rendering can decide intended behavior.

**Do not mix policy changes into the exact optimization.** If testing alternative policy, compile native vs selector corrected to `min_f1 < min_f0` (or explicit group min) alone, inspect resolve depth/normal/ID and actual downstream lighting on thin foreground geometry, rare background coverage, sloped surfaces with all differing sample depths, ties, alpha-to-coverage, subpixel edges, camera motion, near/far depth ranges. Assess image stability and correctness vs supersampled reference, not global-min identity alone. No native defect asserted until visible/authorial evidence.

## Native acceptance

Run a separate GPU A/B with actual D24/D32 multisampled texture and per-sample depth, distinct RGBA8 normal/roughness and RG8 IDs. Test all finite equality partitions and sample positions, equal and near equal represented depths, reverse-Z clears, triangle edges and thin overlapping objects. Confirm same index via explicit diagnostic and byte-identical all three output attachments and downstream images. Test NaN only when native depth pipeline explicitly supports those values; avoid relying on undefined behavior. Both GI and VoxelGI resolve, 2× unchanged, 4×/8×, partial workgroups, stereo, dynamic res. Inspect real ISA instruction and register counts, timestamps for resolve then full frame with identical scenes; dense geometry, sky, every-depth-distinct slope and two-layer edges. Current source-only performance hypothesis may be dropped if texture bottleneck or shuffle/register overhead dominates.

No engine patch, production/default change or GPU claim.
