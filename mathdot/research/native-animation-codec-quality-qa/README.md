# Native animation compression quality gate: time grid, bounded key reduction and raw fallback

Offline authoring/exporter QA research only. No engine source/default/automatic runtime change, no wrapper, real game assets or user PC/GPU use. Actual official Godot 4.8.stable.official.6b1d9928d CPU Animation resource creation, compression, serialization, reloading and native interpolation. All clips original synthetic. Actual current Mathdot compression source parity checked against official stock: scene/resources/animation.cpp Mathdot blob c57f0f12f2f500f02d74d597913af4a0ff90807b, stock 8e90c0341df4e3c7bb8d9d6fb2ad7a8fb9f17e05. _compress_key through compressed position/scale decoder body exactly identical (18,352 chars), blend-shape compressed interpolation body 739 chars identical. Actual current Mathdot matched native build NOT run. Current vector3 optimizer differs stock; separately source-emulated using actual Godot arithmetic, see below. No rotation/quaternion compression recommendation or hierarchy/world-space/contact error guarantee.

## Source-grounded issues and restricted math

Current compress() maps original key time to integer frame with fast_ftoi(time*fps) and stores original key value. Compressed position/scale/blend-shape interpolation always linear, independent of authored nearest/cubic/easing settings. Position/scale quantization uses per-track AABB 16-bit downward codes, blend shape fixed [-8,8] range. Compression is documented lossy; these are observed limitations relevant to author tolerance, not blanket bug claims.

For explicitly authored **nonlooping, linear unit-transition** position/scale/blend-shape tracks, first/last keys within clip, no duplicate or nonincreasing original or compressed key times, source and extracted compressed tracks piecewise linear. Difference affine on each interval of union of knot times; Euclidean norm convex, so maximum over interval occurs at endpoints. Thus exact real-arithmetic max error from union knots, not dense sample alone. Verify actual native extracted-key model against native playback at every union knot, midpoint and 1025 independent uniform times. Refuse duplicates regardless of their possible harmless page origin; no assumption compressed page boundary continuity when decoder key extraction ambiguous. Actual float32 residual is empirical, not outward interval proof. Explicit author thresholds here position .0005m (0.5mm), scale .002 vector norm, blend shape .002 scalar; knot error≤tol−2e-6, actual midpoint and dense≤tol, model residual≤2e-6. Both original in-memory and actual serialized raw asset reference must pass, including raw roundtrip. No threshold relaxation.

Sparse grid bracketing: for each original linear breakpoint retain floor/ceil frame times, sample **native source interpolation** at those grid times, include endpoints, deduplicate. Outside cells containing a breakpoint, piecewise-linear reference reproduced exactly in real arithmetic before value quantization; inside cells error remains finite and tested. This differs from storing original value at shifted integer time. Strong baseline uniform grid sampling same native source. Redundant grid neighbors caused by actual serialized near-grid times deliberately retained rather than relying on tolerance. Time-synchronized RDP key reduction: split at worst interior key error under endpoint interpolation, target 1/4 author budget; continuous bound for linear source in real arithmetic, final actual serialized/codec guard always required. Native stock Animation.optimize default plus codec, native optimize raw, RDP raw, RDP original codec, RDP bracket, and current-Mathdot optimizer source emulation analogues compared. Try native fps120/240/480/960, page8192 and explicit small page512 stress; choose smallest actual serialized .res among accepted options, or raw unchanged if no smaller acceptable. Size includes native resource overhead, not mere compressed payload, no runtime memory/playback speed claim.

## Actual corpus and results

23 clips, each three native tracks (position, scale, scalar blend shape). 18 eligible across six families×3 seeds: grid-aligned smooth, irregular off-grid smooth, pathological narrow subframe pulse, large position range quantization, redundant exact linear motion, dense 2s page stress. Five explicit unsupported modes nearest, cubic, nonunit transition/ease, loop, blend outside [-8,8]. All 716 actual native candidate configurations compress where applicable, serialize/reload, sample successfully; zero build/reload failures. Original raw resources also serialize/reload. Actual raw roundtrip on31 tracks exceeded an initial overly strict 1e-7 diagnostic, max ~2.45e-5m for large range (original vs saved); retained failed diagnostic and separated actual raw asset reference from in-memory author reference. Final unchanged authored thresholds must pass both. No equality claim raw serialized vs original.

| eligible method (best accepted across tested settings, raw fallback) | smaller clips /18 | total actual .res bytes |
|---|---:|---:|
| raw source |0|90,054|
| original native default120 |3 pass|not selected if fails|
| original native adaptive fps |11|45,893|
| bracket adaptive fps |12|45,750|
| uniform adaptive fps |3|49,649|
| native stock optimize+original codec |7|82,877|
| native stock optimize+bracket |8|84,366|
| native stock optimize raw |6|86,186|
| Mathdot source-emulated optimize variants |same as stock on corpus|same|
| RDP original codec |12|40,418|
| RDP bracket codec |12|43,566|
| RDP raw |9|67,206|
| smallest guarded option |12|**40,187**|

Final eligible reduction55.38% actual .res bytes, best3 native default original (grid-aligned),6 RDP original compressed (irregular/dense),3 native optimized raw (redundant linear; smaller than compressed and editable),6 raw unchanged. All5 unsupported raw. Bracket helpful at lower fps and dense stress, but not final smallest when strong RDP/native optimize raw included. No unconditional bracket superiority. Accepted native model residual max1.788e-7, dense error above union-knot max1.686e-7 within 2e-6 numerical margin. No formal outward FP guarantee. Prior initial native/original/bracket/uniform result and stronger stock-only baseline preserved, not overwritten.

Native default120 irregular clips duplicate1–4 key times/track, position dense error2.8–3.2mm. Narrow subframe pulse default ~108mm position, .154 scale, .786 blend error, all tested fps/candidates refuse. Large position range value quantization ~3.77–3.83mm even aligned; no higher-FPS rescue, raw. Dense stress default120 duplicate80 times; bracket/uniform120 actual ~4.3KB vs17.8KB raw, bounded RDP+480 codec ~4.07–4.16KB. Page512 stress conservatively refuses all due duplicated page/collision times; one original clip blend error .2424, but some bracket/uniform candidates have small errors despite duplicates. No blanket claim every duplicate is visible defect, no bypass. Actual native nearest compression changes position .198m/blend .896; cubic .020m/.090; ease .050m/.225; blend outside supported range clips error4.0. Loop mode example small error but refused by scope, no loop continuity claim.

Actual stock optimize raw on dense traces pos1.46–2.43mm vs .5mm authored budget; local velocity heuristics are not absolute error certificate. Important source nuance: current Mathdot vector3 optimizer compares vector velocity difference, while stock compares speed magnitude. Source emulation current (same Godot native vector arithmetic, not matched Mathdot native code) yields identical aggregate sizes on these18 clips. Separate equal-speed reversal control: actual stock optimize removes middle and last to1 key pos/scale, errors .1000000015m/.1000000238 at midpoint; current-Mathdot source emulation retains3, zero midpoint error. Blend shape both retain3. This corroborates existing Mathdot fix rather than treating stock problem as current engine bug. Current source optimizer emulation uses documented default precision/velocity/angle; no bit-exact arbitrary edge claim.

## Reproduce
```sh
python generate.py
godot --headless --path . -s probe.gd
python analyze.py
```
NumPy. Native resource file saved/reloaded and measured in isolated temporary project only, deleted at end. Exact fixture, raw native result and prior stages archived gzip, hashes data.sha256. If archive split, concatenate `*.part00 ...` then gzip -d. Native logs compressed; initial raw-roundtrip diagnostic failure and current source emulation separation retained. Source-only optional offline exporter/QA candidate, **not default**. Actual real clips, rotation compression, animation hierarchy/contact/world-space deformation, looping/nonlinear interpolation, arbitrary page layouts and actual game playback still need separate tests.
