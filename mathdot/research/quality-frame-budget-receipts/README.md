# Quality versus frame budget: actual PC receipts, not an automatic optimizer

Research only. Mathdot base bf41ec6f404134866689e719403b9dfd13d73247, Cloud board f76a70a36bbc23cbae8fa59f1650c40594c8b953, PC receipt branch `review/to-cloud-claude-pc-claude` head 7aac3b29ee8531032067067ad1dcb2539624a3ef. No game/source/PC changes. All current available receipts are older synthetic Cloud scene versions or individual real-game timings, not real game full combined quality scores. **HOLD global quality optimizer; use measured presets and economical factorial follow-up.**

## 1. A real quality/cost choice: reflective floor quarter rays

Six actual RX9060XT PC retained [palace JPEGs and timings](https://github.com/kasherdata/Mathdot/tree/7aac3b29ee8531032067067ad1dcb2539624a3ef/mathdot/notes-to-cloud-claude/together-9f7e588d1f) from 1920×1080 hardware timing rows. Pictures were downsampled to1280×720 and JPEG encoded. Actual images inspected: old native SSR misses or smears lamp/object reflections; traced full and quarter both reconstruct broad floor/pillar reflection, quarter loses some sharp detail on the first mirror sphere. [Cloud composite](https://github.com/kasherdata/Mathdot/blob/review/claude-cloud-together-3/mathdot/checks/traced-reflections/pictures/palace_floor.jpg), blob b3d6c9bb4dabbe57e48be23a7a1ddb19ebc004ea, separately shows these broad shapes present in path tracer. Cloud image is older software-rendered, darker indirect illumination; not a matched reference for PC rows. PC D3D12 ceiling leak in old build, since fixed; don't infer current quality from that artifact. No actual full-resolution physical reference/temporal error for these PC rows.

Use each same-backend full-ray JPEG as an explicit **appearance-preservation target**, not physical truth or actual perceptual score. Measured direct RGB display code difference (0–255), predefined floor lower37% and sphere-band x40–72%, y46–65%. Image bytes fetched read-only via GitHub, actual Git blob hashes independently verified by metric script. Full is zero by definition, not proof best picture. 

|backend|mode|GPU median ms|GPU p95 ms|whole MAE to full|floor MAE|sphere band MAE|floor pixel frames >10 code % (single image)|sphere band >10 %|
|---|---|---:|---:|---:|---:|---:|---:|---:|
|D3D12|native|3.693|3.834|7.566|13.164|14.626|61.71|49.15|
|D3D12|quarter|4.956|5.109|1.190|.842|2.295|.138|3.783|
|D3D12|full|5.685|5.834|0|0|0|0|0|
|Vulkan|native|3.225|3.401|7.033|12.882|12.175|65.12|48.47|
|Vulkan|quarter|4.661|4.823|1.035|.796|2.482|.276|5.577|
|Vulkan|full|5.530|5.690|0|0|0|0|0|

Quarter cuts .729/.869 ms over full (D3D12/Vulkan), retains most broad appearance; still 1.263/1.436 ms over native. All three on measured cost/appearance Pareto, with worst backend p95 3.834/5.109/5.834. This supports **try quarter rays for reflective floors first**. If user values close-up chrome/eye-like highlights, full option may be appropriate but require motion and actual path-traced/reference ROI validation. Never force full globally. Old roughness caps .5/.3 saved further time (D3D12 4.64/4.62, Vulkan4.29/4.28; no matching retained pictures), need actual capture before choosing over quarter. A cheaper cap and quarter combination is not yet a measured row. 

Reproduce `python reflection_preservation.py <folder>` with six exact files from receipt d3d12/vulkan directories renamed {driver}_native.jpg (reflections-palace-2-godot.jpg), {driver}_full.jpg (-3-traced.jpg), {driver}_quarter.jpg (-4-traced-quarter-rays.jpg). Uses Pillow/NumPy, no GPU. Raw bytes not duplicated into this branch. Result JSON preserves exact Git blob SHA, full region metrics. JPEG compression/downsampling and deterministic single scene snapshots may hide sparkle/flicker; do not use as a quality acceptance metric alone. A physical reference should be the same camera, geometry, exposure, illumination, output and current build, with verified SDFGI/D3D12 fix.

## 2. Actual path-tracer ROI evidence: detailed GI v2

[light2 PC receipt](https://github.com/kasherdata/Mathdot/blob/7aac3b29ee8531032067067ad1dcb2539624a3ef/mathdot/notes-to-cloud-claude/light2-a38a2903e7/results.md) reports five integer display-code brightness locations in hall, reference [53,37,31,60,14] (left wall, far wall, ceiling, arches, floor). This is physical target **only for those five values**, no texture/variance/crawling score. Name "native" is its best-settings SDFGI+SSAO/SSIL baseline (new GI replaces AO/SSIL). 

|backend|mode|GPU median ms|ROI mean abs error|worst ROI|
|---|---|---:|---:|---:|
|D3D12|native|4.549|5.2|9|
|D3D12|quarter|4.624|5.4|14|
|D3D12|full|7.988|5.6|14|
|Vulkan|native|4.165|8.2|11|
|Vulkan|quarter|4.683|4.4|8|
|Vulkan|full|9.262|4.4|8|

Measured aggregate fronts: D3D12 native only, Vulkan native and quarter, but D3D12 quarter improves far wall substantially and PC Claude saw fewer color blotches; not dominated if far wall/other appearance given special priority. Across both backends, observed robust worst p95/mean error/worst ROI: native4.806ms/8.2/11, quarter4.838ms/5.4/14, full9.427ms/5.6/14. Native and quarter trade off average vs worst region; full adds 3.364/4.579ms over quarter without observed five-ROI improvement. With integer roundoff assumption ±.5 code each, absolute difference interval ±1 code: robust mean intervals native[7.2,9.2], quarter[4.6,6.4], full[4.6,6.6]; robust max intervals native[10,12], quarter/full[13,15]. Not confidence intervals or full quality, cannot claim exact equality. Whole-frame wall time max6.335/7.589/14.397, so GPU budget alone not gameplay FPS.
**Recommendation:** avoid full GI rays unless new motion/reference shows compelling benefit. Quarter v3 is next candidate, not v2 default based on stale driver mismatch. [Cloud v3 reference](https://github.com/kasherdata/Mathdot/blob/review/claude-cloud-visible-gi-3/mathdot/checks/detailed-bounce/README.md) reports full picture software error hall11.9→5.3, face14.9→6.0, angled hall12.9→6.4; latest PC v3 timings missing and angled leakage increases vs v2, do not combine those quality scores with v2 timings. 

Other actual/partial quality evidence: VRS wall D3D12 adaptive plain region max1/255 detail identical, .630→.592ms no MSAA, useful within stated bound; actual game .2 quality not judged. Applied1 skip-empty-SSIL and sun-shadow reads paired pixel parity, already default after real timings. Applied5 ground actual reference quality 960×540 D3D12 mean2.71→2.32 bent shadows→1.45 DEPTH, but game quay 1080p FSR4 cost4.12→6.82 with different scene/camera, not a valid paired quality frontier. Applied4 alpha/wind, film artistic preference, water animation, frame capture color difference between drivers: each is valuable evidence but not common objective quality. Do not assign feature utility scores arbitrarily. Driver agreement is not ground truth. 

## 3. Fixed measured presets, greedy and robust budget

Old same-harbor [together receipts](https://github.com/kasherdata/Mathdot/blob/7aac3b29ee8531032067067ad1dcb2539624a3ef/mathdot/notes-to-cloud-claude/together-9f7e588d1f/results.json) actual rows: baseline, single reflection/sky/film/water, all4, all4 full rays. No matched physical reference or user target utility, so **quality=null** and no quality Pareto. Same camera, older versions; moving water/clouds change naturally. Only enumerate measured presets, not assumed cost sums.

|preset|D3D12 median / p95|Vulkan median / p95|worst backend p95|
|---|---:|---:|---:|
|all off|2.879 /3.181|2.365 /2.656|3.181|
|reflections|3.876 /4.020|3.281 /3.534|4.020|
|sky|3.456 /3.647|2.800 /3.089|3.647|
|film|3.229 /3.422|2.625 /2.886|3.422|
|water|3.599 /3.735|3.061 /3.259|3.735|
|all4|5.237 /5.357|4.725 /4.882|5.357|
|all4 full rays|5.534 /5.656|5.030 /5.161|5.656|

Single-marginal additive prediction all4 D3D12 5.523 vs actual5.237 (interaction −.286ms), Vulkan4.672 vs actual4.725 (+.053ms). Even idealized equal-effect-count greedy (not quality) at D3D12 median budget5.3 incorrectly rejects actual fitting all4, at Vulkan4.70 incorrectly admits all4. Any other subset not measured. Empirical robust p95 across both backends: all4 feasible at5.4ms, full at6.25ms on **that synthetic old harbor only**. New light2 all-five quarter GPU p95 ≤6.18 but whole frame12.67ms actual D3D12; do not infer 160FPS. No extrapolation to real 4K/FSR4.

A robust measured decision chooses from rows with max(scene,backend,repeat) empirical p95 <= frame budget and no failed motion/ROI constraints; Pareto lower cost plus lower reference error vector or stated user quality ranking. P95 is observed statistic, not a guaranteed upper bound on future frames. If repeat intervals or per-region quality uncertainties exist, conservative dominance requires upper cost/error of one no worse than lower cost/error of other, across required scenes. Unknown quality is unbounded/unknown, not zero: no global optimizer can choose reliably. Additive multiple-choice knapsack assumes independent marginal utilities and costs; actual interaction already disproves simple cost separability. Even hypothetical interaction interval estimated from one all-on row is not valid bound for unseen subsets. Use measured combination enumeration (8 rows for3 binary choices) and a constrained surrogate only to propose further expensive configurations, never claim predicted combination as measured. `pareto.mjs` exactly reproduces measured fronts/cost-only greedy and robust lists with input together-results.json, light2-results.json, reflection-preservation.json. All quality vectors distinct, never rescaled into false cross-feature utility.

## 4. Efficient follow-up matrix on one current combined build

Do not rerun all old things or duplicate existing Cloud 37 upcoming rows unless exact matching version/setting unavailable. Current `review/claude-cloud-together-3` holds GI v2; v3 `review/claude-cloud-visible-gi-3` exists but not timed. PC/Cloud coordinate final combined version and hold every other switch, camera, resolution/internal FSR, exposure, seed, material, sky/film state and animation phase fixed. Reference captures must have matched scene and current screenshots. No engine edits here.

Define cheap contenders: G0=SDFGI best + SSAO/SSIL; G1=detailed GI v3 quarter with SSAO/SSIL off (actual replacement); R0=native SSR; R1=traced quarter at documented fixed max roughness (record actual option); W0=plain water sheet; W1=new water full on. Same sky/film settings for every row, not mixed "all" packages. 
* Palace/hall no water: (G0,R0),(G1,R0),(G0,R1),(G1,R1). Four rows per backend/camera; test polished floor and face in dark, door/occlusion motion. Captures show whether GI and reflections amplify/suppress shared specular energy or compete for work. 
* Harbor with water: full 2³ =8 rows for G×R×W (including baseline, individual and pair combinations and all3). Water can use independent screen reflection and may overlap new traced reflections; exact combination essential. Use new water without reflections as one extra row at selected G/R, and if needed a second at native G/R, because original no-reflection vs full had large cost but quality missing. Actual old combined harbor included different sky/film, cannot subtract to manufacture these costs.
* Only after stage1 acceptance: at winning combo, compare reflection roughness .3/.5/default and full vs quarter, GI full vs quarter (separately; two extra high-ray rows, both-full only if both qualify), close chrome and dark moving face, no full-ray default. If water-dense, no-reflection compare at selected G/R. Avoid combinatorial search until meaningful utility measured. 
* Primary actual D3D12/FSR4 and chosen real camera, Vulkan separately matched internal size for portability/lights. Quiet PC, same GPU build, p50/p95/whole frame, per-feature GPU labels and actual FSR internal settings, randomized or ABBA repeats. Capture static full-reference path trace if available in synthetic scene; actual game high-quality reference as **surrogate only**, subjectively judge owner-approved art; one temporal clip per row (face/occlusion, floor/glints, water motion), ROI error and worst-tail, physical or appearance metrics stated, user quality choices. Hard refusal on leaks, ghosts, flicker, lost skin/silhouette; no arithmetic score washes defects out. Use full reference common to comparable rows, not per-effect incompatible targets. 
* Exact enumeration stage1 12 rows across two scenes per backend (current matching 37-row results may cover singles/baseline, reuse), then ~4–6 specifically requested missing comparisons per relevant scene. For two drivers and two resolutions only run expensive full set first on primary real resolution, replicate shortlisted rows; no unsupported global 27+ combinations. A fixed quality preset per scene is likely more appropriate than engine-global switch. Choose all-off/native as safe baseline, quarter GI/reflections and selective water as individually adjustable candidates after actual quality/cost. Keep film per-Environment (owner liked, not universal), avoid whole-quay DEPTH; actual real scene pass attribution still pending. 
