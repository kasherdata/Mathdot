# Conditional 32-bit clustered depth-list encoding (research only)

Independent cross-lane extension of [exact Forward+ range clip research](https://github.com/kasherdata/Mathdot/tree/review/forward-cluster-exact-range/mathdot/research/forward-cluster-exact-range), based on existing cluster storage at commit2d19cc1ad9dba91e749861890afaf864251eeff7. **No implementation, no PC, no GPU, no engine/default change.** This is a small exact-integer encoding hypothesis, not a claimed universally faster native renderer.

The existing 32-bit per-tile-per-depth-slice word stores 16-bit min index plus 16-bit exclusive max. It also uses a separate screen-tile-wide bitset. Even with exact index-range clip, inactive elements within the min/max interval can remain candidates. Existing light data is sorted by camera distance, but differing light radii, position and tile overlap mean active depth intervals need not form contiguous index runs. Related primary background: [Clustered Deferred and Forward Shading, Olsson et al. HPG2012](https://diglib.eg.org/items/6342d4d6-5220-4376-a5c6-a153058f4a3c).

## Source contract

[cluster_builder_rd.h](https://github.com/kasherdata/Mathdot/blob/2d19cc1ad9dba91e749861890afaf864251eeff7/servers/rendering/renderer_rd/cluster_builder_rd.h#L236-L415), blob49b039a997cf1f57009458c871f88c1ae5a39e90, assigns original indices monotonically by type on each add_light and add_box; global insertion index also incremented. [cluster_store.glsl](https://github.com/kasherdata/Mathdot/blob/2d19cc1ad9dba91e749861890afaf864251eeff7/servers/rendering/renderer_rd/shaders/cluster_store.glsl), blob64a145f3c6e6b7c30719271aa06a94b77061ec6f, iterates render element words ascending and findLSB ascending, so each tile's per-depth-slice active items of one type occur in increasing original index. That ordering supports streaming selection of the largest known gap in a single pass. Do not reorder type items (particularly reflection/decal accumulation).

For a sorted sequence of active ids s0<...<sn, any consecutive gap (s_i,s_{i+1}) contains no active element. Select the largest gap so far, retain enclosing min/max and exclude that gap in the read mask. Since all subsequent active indices grow, selected gap cannot be filled later. This is exact absence evidence, not a guessed size threshold. Other absent gaps remain conservative false positives.

## Same-size candidate layouts (still one uint32 slice word)

**A. Exact bitset for N≤32.** Store one bit per active element, clear zero = empty. Derive first/last from set bits, or directly use mask for first word. This is exact producer occupancy for each slice; no extra per-slice bytes. For actual count not configured capacity, a coherent format flag must accompany this across all producer/reader/debug/fog paths; an early candidate could use globally all types≤32 rather than per-type format selection, if actual metadata available. This is not assumed implemented.

**B. Two intervals for N≤256.** Four 8-bit inclusive endpoints, two intervals. Invalid interval represented as min255,max0, so an unambiguous empty representation exists even when index255 is valid. XOR packed state with 0x00ff00ff, meaning buffer clear zero still corresponds to both intervals empty. On first item set first=[i,i]. Each next item at increasing i: compute new empty index gap after latest item; if larger than retained gap, merge old first/second into first and start second at i, otherwise extend last interval. Decoding is union of exact clipped intervals A and B, AND tile occupancy. This also removes partial-word gaps. Full-span control behaves exactly like one interval. Requires only stored extrema plus gap endpoints.

**C. Largest empty word gap for N≤1024.** 10 bits min inclusive, 10 bits max inclusive, 5 bits gap-first word, 5 gap-last word inclusive, 2 flags (nonempty and gap-present). Excise only **entire** empty 32-index words. When active ID i arrives after last old_max, candidate absent full words lie strictly between old_max>>5 and i>>5; retain greatest length. No gap when consecutive words. Empty all-zero is natural. Exact range remains the base. Gate on true capacity≤1024 and source monotonic insertion; do not truncate on overflow.

**D. Coarse occupancy challenger.** 2ceil(log2(capacity)) extrema bits +1 nonempty flag, use remaining bits to mark fixed, power-of-two index buckets. Choose smallest bucket size for which total≤32 bits. Up to64/128 can use 16 small buckets; larger sizes use whole-word group buckets. Decode mask ∩ exact outer interval. This is only a correctness/iteration-count model; current fixture decoder loops per bit and is intentionally not a claimed efficient shader. For ≤32 exact bitset supersedes it. Candidate C and D have no guaranteed speedup. For >1024, existing layout with exact range remains fallback; no engine format or ABI changes proposed now.

All consumer and producer formats must match. Source files already detached from actual changes: Forward+ vertex/fragment helpers, volumetric_fog_process, cluster_debug, cluster_store and relevant uniform/storage/format signaling. Scan any additional consumers prior to implementation. Need no extra **per-slice buffer** bytes, but potentially new mode uniform bits or specialization and producer ALU work. No global buffer growth claim without full engine integration. No exact proper radiance/visibility claim beyond producer occupancy.

## CPU compiled evidence

```sh
python3 extract.py /path/to/Mathdot/servers/rendering/renderer_rd/shaders/forward_clustered/scene_forward_clustered.glsl
g++ -std=c++20 -O3 packed.cpp -o packed
./packed > packed.log
python3 summarize.py packed.log
```

Exact baseline source extraction verifies pinned Git blob. Packed variants tested against exact range and independent active-occupancy bit masks. 90,112 sorted occupancy subsets including exhaustive 65,536 subsets with capacity16, and 4,096 mixed/adversarial subsets each of32/64/128/256/512/1024: 323,584 word checks, zero missing true active bits, zero extra bits outside the exact range; exact small direct masks matched occupancy. Controls include all active, empty, narrow endpoints, repeated alternating word gaps, sparse random and dense random. These tests assume source ordering, assert monotonicity, bound index capacity. No claims for unordered or out-of-capacity input: prospective implementation must guard/refuse unsupported format before writing any shared buffer.

Source-like synthetic tile coverage, same nearest camera distance proxy and 32-depth bins as prior source-like research. New branch model uses 2 subgroup widths (32/64), 4 extent regimes, 7 candidate capacities, 8 scenes ×64 subgroups ×4 camera depth/tile patterns. 1,792 aggregate-source workloads; no active candidate lost, no extra outside exact-range baseline. Here N represents both populated/model capacity; actual renderer capacity may be higher than active counts, so conditional mode hit rate not measured. All tests use **exact-range baseline**, not buggy old source clipping. Log SHA256 b344f4e26bd422aaeac337cde37148c4bd0b8b6b8882c137f3b7ff0d8cabeb0b.

Representative reductions in per-lane candidate iterations beyond exact range (not FPS):
| Capacity | Extent | exact/coarse | largest full-word gap | two intervals |
|---|---|---:|---:|---:|
|32|wide|23.17%|0.00%|12.81%|
|64|medium|7.31%|0.00%|12.66%|
|128|medium|6.70%|0.03%|14.67%|
|128|wide|3.55%|0.00%|10.70%|
|256|local|0.75%|0.75%|12.65%|
|256|medium|0.39%|0.38%|13.40%|
|256|wide|0.07%|0.07%|9.31%|
|512|local|0.63%|4.56%|N/A|
|1024|local|0.39%|11.96%|N/A|
|1024|wide|0.00%|1.85%|N/A|

For all-depth/all-tile volumes all candidates save zero. Small local volumes with ≤32 can already have narrow contiguous ranges, so exact bitset saves little in that case (0.21–0.34% model). Two-interval closest to meaningful incremental benefit in mid-size workloads; 1024 gap only saves meaningful candidate operations in sparse localized regime. Coarse occupancy weak for larger capacity, likely not worth producer/reader complexity. No timing or GPU assertion, no lower recurrence loops count guaranteed. Existing exact range is cheaper and remains stronger validation priority.

## Integration handoff and HOLD gates

1. First finish separate exact interval-mask GPU A/B acceptance (including producer visibility correctness and fog). The packed scheme is a follow-up, never mix changes while measuring.
2. Instrument actual per-frame max type count/allocated capacity, minmax inside-gap count, per-slice largest gap and actual shader candidate counts for light/decal/probe/fog. Establish whether ≤32 exact, ≤256 two-gap, or ≤1024 word-gap regimes occur often enough. Use pure exact baseline when none beneficial; avoid premature conditional on count alone. Check zero gain broad-volume and empty scenes.
3. Propose fully shared format descriptor selected **before** cluster generation and read by every shader consumer; global format easiest, per-type may be more useful but higher complexity. GPU/CPU exact producer readback compare to source active slice occupancy. Verify near/far touch expansion, subgroup lane divergence, clipped final words, empty/tail types, malformed/capacity guard, reflection/decal order, MSAA, orthographic/perspective, volumetric fog. No discarded active item. Actual raw HDR images and per-light independent reference required, not CPU model.
4. Compare exact-range baseline and isolated each format on same Vulkan build/device/scene; producer pack compute time, surface shading, fog and full frame timestamps; alternating warmed measured runs. Any actual light/reflection/decal/fog correctness loss blocks. If producer extra ALU offsets reader gains, hold/discard. Larger-gaps do not imply cheaper loops if subgroup includes other lanes; measure.
5. **Recommendation:** exact≤32 is mathematically simplest conditional format; ≤256 two-interval option next if actual interior gaps substantial; ≤1024 word-gap as specialist only. Coarse group HOLD. A new layout is materially more risky than simply correcting mask clipping, keep experiments separate. No code or defaults changed.
