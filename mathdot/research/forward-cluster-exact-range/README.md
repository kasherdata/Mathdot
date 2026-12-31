# Exact interval clipping for Forward+ cluster words (research only; GPU handoff)

**Disposition:** strong exact arithmetic correction candidate to evaluate on real hardware. No engine shader modification, no production/default change, no GPU or PC use. This checks actual current Godot/Mathdot source, not a claim of new mathematical invention. Base commit 2d19cc1ad9dba91e749861890afaf864251eeff7.

## Existing clustered workload and source

Clustered forward methods reduce per-fragment light operations by organizing lights spatially; see [Olsson, Billeter and Assarsson, Clustered Deferred and Forward Shading, HPG 2012](https://diglib.eg.org/items/6342d4d6-5220-4376-a5c6-a153058f4a3c), and [Filament's public clustered forward rendering notes](https://google.github.io/filament/Filament.md.html). The following is an independent exact bitmask audit, not imported implementation.

* [cluster_render.glsl](https://github.com/kasherdata/Mathdot/blob/2d19cc1ad9dba91e749861890afaf864251eeff7/servers/rendering/renderer_rd/shaders/cluster_render.glsl#L109-L159), blob80d7a0b6a22d86d34fb10a49ab64db8e4ed4b4cd4: tile occupancy bits and 32 depth-slice bits per volume.
* [cluster_store.glsl](https://github.com/kasherdata/Mathdot/blob/2d19cc1ad9dba91e749861890afaf864251eeff7/servers/rendering/renderer_rd/shaders/cluster_store.glsl), blob64a145f3c6e6b7c30719271aa06a94b77061ec6f: source tile membership and volume depth min/max; produce tile-wide item bitset and a packed pair of inclusive minimum index, exclusive maximum index for each depth slice. Empty range word is zero. This intentionally loses exact depth occupancy information **inside** the resulting interval.
* [scene_forward_clustered.glsl](https://github.com/kasherdata/Mathdot/blob/2d19cc1ad9dba91e749861890afaf864251eeff7/servers/rendering/renderer_rd/shaders/forward_clustered/scene_forward_clustered.glsl#L164-L178), blobd001bd4c55423da97066524ae892c890f3f6e7e7: identical range helpers at lines173–178 and1141–1146. Vertex light paths at567,601; fragment decals1598, reflections2183, omnis2859, spots2920, areas2981. Fragment subgroups broadcast the minimum start word, maximum end word and merged candidate bits, then check each lane's local mask before light evaluation. Vertex paths do not widen traversal via subgroup but can over-include final-word bits. Existing clipping uses:
```
local_min = clamp(z_min - i*32, 0, 31);
mask_width = min(z_max - z_min, 32 - local_min);
```
* [cluster_debug.glsl L91–106](https://github.com/kasherdata/Mathdot/blob/2d19cc1ad9dba91e749861890afaf864251eeff7/servers/rendering/renderer_rd/shaders/cluster_debug.glsl#L91-L106), blob0034de8c91046a3613b01226eeb55d11a0430835: explicitly tests each item index >= minimum and < maximum, corroborating intended interval.
* [light_storage.cpp](https://github.com/kasherdata/Mathdot/blob/2d19cc1ad9dba91e749861890afaf864251eeff7/servers/rendering/renderer_rd/storage_rd/light_storage.cpp#L890-L981), blobc03644f24ff3d729179e580ac640a9be3b9fbe69: actual light order sorted by Euclidean camera distance, not pure view-Z. Reflection probes separately sorted by size and decals may have ordering requirements; do not reorder.
* [scene_forward_lights_inc.glsl L461–525 and L790–823](https://github.com/kasherdata/Mathdot/blob/2d19cc1ad9dba91e749861890afaf864251eeff7/servers/rendering/renderer_rd/shaders/scene_forward_lights_inc.glsl#L461-L525), blob2449897c99e8b445f24aef0a15e0639c1e0cc0d0: finite light radius attenuation can be zero even when evaluated; work removed is **candidate iterations**, not necessarily full shadow/shading operations. No assumed direct conversion to frame time.

## Exact mathematical intersection
For global half-open interval [a,b), the local word i corresponds to [32i,32i+32). Its correct local range is [clamp(a-32i,0,32), clamp(b-32i,0,32)). If endpoints equal, mask is zero. Otherwise insert hi-lo ones at lo. This follows directly from intersection of half-open integer intervals. Existing width is global interval length, not the length in the current word. It also clamps the start_index to 31 rather than 32, so a preceding word traversed because another subgroup lane needs it can retain an unrelated bit.

Examples with all tile bits set:
* [1,2), word1: baseline includes bit0 (=light32) despite being beyond max; exact zero.
* [64,65), word0: baseline includes bit31 despite being below min; exact zero.
* [29,35), word1: baseline puts six bits in the word, but only local0..2 (global32..34) belong.
* [0,0) and [0,32), word0: exact agrees.

No false negatives from old formula on valid ranges; excess bits only. Proposed review expression (not engine implementation):
```glsl
int lo = clamp(int(z_min)-int(i)*32, 0, 32);
int hi = clamp(int(z_max)-int(i)*32, 0, 32);
return lo >= hi ? 0u : bitfieldInsert(0u, 0xFFFFFFFFu, lo, hi-lo);
```
Bounds are safe for valid packed 16-bit endpoints and actual word traversal. The conditional avoids a bitfieldInsert offset32 case. This does not fix any prior malformed packed ranges, overflow outside producer invariant, interval gaps, or upstream geometry/raster-volume coverage errors. Crucially, formerly over-admitted light candidates may mask an upstream cluster coverage bug: require actual image correctness, not merely identical source contract.

## Compiled evidence (CPU only)
The extractor verifies pinned full shader Git blob and identical two actual helper definitions. C++20 probe compiles the unmodified source helper with GLSL bitfieldInsert emulation; independent reference enumerates all 32 global item bits and exact interval membership. GCC14.2 -O3 on Dot cloud.
- 298,377 exhaustive checks for all valid pairs 0≤a≤b≤256 across9 words: 204,928 erroneous baseline word masks, 3,310,880 extra bits, zero missing bits.
- 500,000 random wide packed endpoint tests through65535, four word-selection categories: 219,968 erroneous baseline word masks, 3,135,633 extra bits, zero missing.
- Corrected mask equals independent oracle in all798,377; no missing baseline or candidate bits. This is CPU integer identity, not compiled GLSL or hardware behavior.

Synthetic source-like coverage model: 8×8 screen tile grid, 32 depth bins, each volume contributes its rectangular projected tile coverage and a depth interval. Per-tile source-style min/max and whole tile bits computed from true interval occupancy. Vary 16–1024 lights, localized/medium/wide/global extent, Euclidean camera-distance proxy sorting and pure depth sorting as a control; 32/64 lane subgroup widths; same-depth, smooth depth, discontinuous depth and cross-tile patterns. 24 scenes per configuration ×128 subgroups per pattern yields10,752 result rows (1,376,256 conceptual subgroups); actual candidate fragment execution is not measured. 0 true-active elements removed and0 new baseline-external candidate bits in every workload. Existing internal min/max gaps remain. Native source producer clips touched near/far bins; model directly supplies contiguous conservative depth intervals, does not simulate volume rasterization, perspective projection, exact light selection, shadow/BRDF or GPU checkerboard arrangement.

Aggregated for Euclidean-distance sort, 64–1024 lights:
| extent | original candidate lane iterations | corrected | producer true occupancy | reduction lane iterations | reduction merged bit iterations |
|---|---:|---:|---:|---:|---:|
| local |27,815,888|16,123,064|10,330,124|42.04%|36.65%|
| medium |232,973,908|172,451,008|99,633,312|25.98%|13.53%|
| wide |1,047,991,264|913,749,476|520,230,824|12.81%|3.15%|
| global |2,340,421,632|2,340,421,632|2,340,421,632|0%|0%|

16/32 lights fit one word and save no iterations, as expected; large/global lights may save none. The number of looped words does not change. Improved local mask can remove both lane-specific expensive work and merged subgroup bit-loop work; exact GPU cost depends on extra clamp instructions, wave divergence and actual renderer workload. No FPS or image improvement claim. The raw results reproduce from fixture, SHA256 b1bcce4e82dc26430c141e351e32a8885f18f4a744dc8cc4fddb6b0cb334f397, aggregate log retained.

## GPU integration handoff (Claude/owner's authorized hardware; not run here)

1. Build paired same-source shader variants of the mask helper only, covering both identical definitions. Keep all other material flags and cluster store formats unchanged. First compile and dispatch isolated compute shader on Vulkan with actual subgroup widths where supported; compare result readbacks against direct per-bit integer oracle, valid packed min/max, words before/inside/after lane interval, 0 and32 widths, empty lane, largest real index, both helper sites. Offline shader compile not available on this cloud. 
2. Instrument debug-only count of per-lane actual candidates and merged candidate iterations, plus source cluster occupancy. Ensure no instrumentation in performance measurement build. Compare with cluster debug counts and per-light CPU/reference enumeration; test producer near/far camera clipping, viewport edges, MSAA, camera inside light volumes, orthographic/perspective, shadow/soft shadow lights, thin geometry, transparent/depth discontinuities, different material/layer/bake static filters, reflection probe order and decals, vertex lighting separately. Validate exact active indices and original ordering. The producer is conservative only if its geometric coverage is correct; any real visual loss blocks adoption, even if integer proof passes.
3. Render reproducible scenes with 1/16/32/64/128/256/512 localized dynamic lights, overlapping large light controls, distant depth layers and cross-tile silhouettes. Include colored omni/spot/area lights, decals, reflections and real stylized RPG stress scene if available, near/far changes, moving camera, per-object light masks. Compare raw linear HDR buffers and displayed image with fixed exposure/random jitter; use one-light-at-a-time or independent exact cluster membership reference if existing output differs. Do not approve missing illumination/shadow/reflection/decal contributions. Check NaN, min/max, PSNR or exact diff as appropriate; an image difference needs explanation, not tolerance-only approval.
4. Measure identical Vulkan pipeline and settings, warm-up and interleaved A/B runs (>300 frames each), gpu timestamp per relevant pass, p50/p95 and full-frame GPU time. Check one-word/global no-benefit overhead runs and high-local-load improvement; no unconditional default on a measured regression. If no material performance gain, consider clip correctness independently with explicit renderer review. Do not change cluster layout or combine with other renderer branches until this is isolated. 
5. Further research (separate, not implemented): if real workloads show many inside-range false candidates even after exact clipping, a sparse second interval split or per-word depth mask might be beneficial, but additional memory/instructions and ordering must be evaluated against existing min/max compression. Source-like fixtures show large residual in medium/wide overlaps; exact clip alone is the low-cost first step.

## Reproduce
```sh
python3 extract.py /path/to/Mathdot/servers/rendering/renderer_rd/shaders/forward_clustered/scene_forward_clustered.glsl
g++ -std=c++20 -O3 probe.cpp -o probe
./probe > results.log
python3 summarize.py results.log
```
No Unreal proprietary code, no engine code modifications; source and math pointers only.