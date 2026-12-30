# Perceptual and temporal acceptance: avoid improvements that merely lower global RMS

**Research-only / proposed offline acceptance suite, not an engine feature or subjective ranking.** No GPU, native renderer edits, user PC or proprietary reconstruction. Base Mathdot 80acbce; Cloud Claude board refreshed, no claimed source paths. This is a deterministic independent challenge, rather than a rerun of all prior Mathdot research. It demonstrates why candidate promotion cannot rely on one averaged metric, even a perceptual one. It also identifies explicit weaknesses in our own guard.

## Primary references and actual evaluator scope

- Andersson et al., [FLIP: A Difference Evaluator for Alternating Images](https://research.nvidia.com/publication/2020-07_FLIP), HPG 2020; official [BSD3 implementation](https://github.com/NVlabs/flip/blob/dde1eca98fae6d95a47386da8aaa9ce9cd649d4c/python/flip_api.py), v1.2 pinned blob e0fd050e15fa90ed095e7a27249f636ef3067a27. Ran its actual LDR algorithm, replacing unavailable OpenCV filter2D only with SciPy FFT correlation and replicate/nearest border semantics. Unused OpenEXR data imports omitted; no vendor code is stored in Mathdot. Independent direct SciPy correlation validation on same pair at 35/67 pixels per degree: max map difference 3.29e−6/7.59e−6, identity zero. Not claimed bit-identical OpenCV/current FLIP. Fixed SDR tone mapping and sRGB, not HDR-FLIP, not a temporal metric. FLIP input reference/test at frames1,5,9 only, 35 and67 ppd separately.
- Wang/Bovik/Sheikh/Simoncelli, [Image Quality Assessment: From Error Visibility to Structural Similarity](https://www.ece.uwaterloo.ca/~z70wang/publications/ssim.html), 2004. Exact standard single-scale SSIM formula on encoded luminance, 11×11 Gaussian sigma1.5, constants .01²/.03², valid 5-pixel border excluded for image mean, character mask interior comparison. No claim neural semantic quality. SSIM and FLIP are strong actual comparators, not straw men.
- Mantiuk et al., [FovVideoVDP: A visible difference predictor for wide field-of-view video](https://www.cl.cam.ac.uk/~rkm38/pdfs/mantiuk2021_VideoVDP.pdf), 2021 and [official implementation](https://github.com/gfxdisp/FovVideoVDP). Models display/viewing conditions, spatial and temporal sensitivity and eccentricity/masking, including flicker. Official implementation depends on PyTorch, unavailable here; **not executed**. Cheap temporal residual bands here are transparent diagnostics, not VideoVDP or calibrated JOD. PC final validation should run official current FLIP/HDR-FLIP and FovVideoVDP with actual display specs and frame rate.

## 1. Frozen multimetric challenge

128×96 ×12 frames each, 4×4 analytic supersampling of authored moving face/body, garments, narrow hair-like strands, eyes/mouth, glints, smooth/dense textured background, dark exposure. Four independently seeded families portrait, dense, dark, ordinary. Motion exact +1/+2px per frame, reference masks/coverage and glints authored before distortion. No real character image, user assets or native engine output. 11 variants per family ×12 frames =6,488,064 evaluated pixel-times, 264 FLIP maps. Broad reference baseline smooth persistent display residual plus tiny changing signal; candidate errors replace much of that residual with local defects. This is a purposeful adversarial comparison, not a model of a specific renderer.

Frozen before execution: require >=5% global linear RMS improvement and all predeclared proxy components <= max(1.10×baseline, baseline+.001). Proxy set: fixed display RMS, reference-normalized local contrast, silhouette/character/glint/chroma/disocclusion region RMS, texture/face high-band error, max 8×8 tile RMS, screen and character temporal residual, exact translated same-covered interior material residual, two fixed temporal bands. Glint uses lower fixed exposure .25 for highlight tolerance; other display metrics use fixed exposure1. Exact semantic masks required as known inputs; no candidate-derived masks to hide its failures. No claim these arbitrary floors are calibrated HVS thresholds or statistically independent. Unknown mask or nonfinite refuses. If no relevant glint or other region is present in actual scene, declare not applicable before evaluating (don't silently drop a failing metric). Baseline near zero requires absolute acceptance floors, not unstable ratios.

Temporal error is difference of **reference residuals**, not raw temporal change: E_t = display(C_t)−display(R_t), metric E_t−E_(t−1). This does not penalize correctly moving/changing content. A static bias has zero screen temporal derivative, but may cause material-relative errors; known previous correspondence can separate. For integer known character translation, warp previous E onto same reference opaque interior and exclude edge/disocclusion, using latter as separate penalty. For arbitrary game motion use actual depth/primitive/material provenance and shared flow/dejitter; don't guess, don't ignore disocclusions. Different motion warp, optical flow failure, camera cuts, TAA jitter/exposure mismatch and UI can invalidate comparisons. Fixed second difference highlights alternation, two-frame difference highlights smoother changes; no display temporal response model.

### Actual execution

| Defect | Global RMS/linear lower than baseline by >=5% | Global SSIM error lower | Global FLIP mean lower (67 ppd) | Full proxy guard refuses |
|---|---:|---:|---:|---:|
| ghost | 3/4 | 0/4 |4/4|4/4|
| silhouette shift |4/4|4/4|4/4|4/4|
| glint removed |4/4|4/4|4/4|4/4|
| localized face blur |4/4|4/4|4/4|4/4|
| texture pop |4/4|4/4|4/4|4/4|
| chroma drift |4/4|4/4|4/4|4/4|
| flicker |4/4|4/4|4/4|4/4|
| positive scaled reduction |4/4|4/4|4/4|0/4|
| static bias alternative |4/4|4/4|4/4|0/4|
| identity |4/4|4/4|4/4|0/4|

Thus RMS and FLIP **mean** can improve strongly while specific reference information is destroyed. FLIP was designed for alternating-image viewing and maps, which should be inspected; this is not failure of the published method itself. For dense scene glint removal RMS ratio .284, global SSIM error .082 and FLIP .355, yet exact glint region at low exposure RMS .05928 vs .01506 baseline (~3.94×); global means are diluted by scene area. Dense flicker RMS ratio .467, FLIP .696, temporal screen .02134 vs .00869 (2.45×), temporal material .03095 vs .01623 (1.91×), fast band .01065 vs .00349 (3.05×). Static-bias and flicker have similar error magnitude but temporal ordering differs. Dark case still rejects injected defects. All gates/test data unmodified after first source commit. Absolute metrics including FLIP p95/character/edge at both ppd in results.json.

The successful 28/28 defect refusal is not a general validation. These defects were deliberately placed near known reference masks, and the comparator differs from candidate in chosen broad residual. No subjective test determines how much any defect matters.

## 2. Independent sparse adversary: even our guard misses most

`challenge.py` adds a static or alternate-frame colored 1×1,2×2,4×4 spot in upper-left background, outside all semantic guides, four amplitudes .02/.08/.2/.5 in linear RGB. Same positive candidate and frozen original thresholds. **23/24 pass** original vector; only largest 4×4 .5 flicker refuses. Some large single-pixel flicker has larger global peak than baseline but global tile/temporal average still hides it. Missing glint mask is detected as unknown_scope, not passed. This is proof the guard is not perceptually complete.

For any region of >=k pixels, largest-k average squared error bounds its mean; max over frames captures worst frame. Global top-k error is exact as an upper envelope but compares different locations between candidate and baseline, so broad high-error baseline elsewhere can still hide a new local defect. Results in challenge-results.json; no new threshold chosen to fit this set.

## 3. Novel useful mathematical cross-connection: *matched-location* regional excess

For synchronized reference R, baseline B and candidate C, per-pixel d_i = ||T(C_i)−T(R_i)||²/3 − ||T(B_i)−T(R_i)||²/3, T fixed display transform. For any region A of cardinality m>=k,

    MSE_C(A) − MSE_B(A) = mean_{i∈A}(d_i)
       <= mean of m largest d_i <= mean of k largest d_i.

This follows simply from order statistics; no segmentation or learned weights. Define E_k = sqrt(max(0,mean k largest d_i)). Then **every** region of at least k pixels has display-code MSE regression <= E_k². At k=1 it is pointwise noninferiority; broader k tolerates a smaller number of individual changes. This is an actual mathematical bound on matched scalar squared error, **not a guarantee of perceived image quality**, cannot fix wrong alignment or make an error threshold meaningful. It does not claim all region errors are small absolute values; a bad baseline can remain bad. Apply separately to temporal residual difference in same screen coordinates, or proven correspondence, and to RGB/opponent-space/exposure transforms. Compare candidate against fixed baseline and reference at each location, preventing baseline's large unrelated defects from hiding new ones. Critical masks still useful (small glint, face, silhouette with physical or aesthetic requirements). Max E over frames, not RMS over whole movie. Partial order statistic can use partition O(N), k=1 simple reduction, tile-wise/structured regions optional. Offline acceptance only, no game frame cost claimed.

Independent `matched_excess.py` executes all original cases, sparse challenge and 8,000 random subset bound tests (zero violations). k=1,4,16,64,256 archived, no threshold fitted. Sensitivity at k=1 using either spatial or temporal bound exceeding fixed absolute display-code RMS allowances:
| allowance | sparse cases refused | positive scaled improvement passes | static bias alternative passes |
|---|---:|---:|---:|
| .01 |21/24|3/4|0/4|
| .02 |19/24|4/4|0/4|
| .04 |15/24|4/4|3/4|

At .02 catches all amplitude >=.08 sparse cases and one tiny flicker (4×4 .02); **five misses remain**, including the three tiny static changes and two smallest flickers. A conservative local comparison can reject otherwise potentially preferable static alternative (0/4 at .02) and even scaled positive temporal case with too-strict allowance .01 (portrait temporal excess .0103). Hence use matched excess as independent quality qualification / screenshot review trigger, not declare a universal pass threshold. Future real scenes calibrate tolerance a priori with display and artist targets, report sensitivity; optional quality tier when true tradeoff intentional. For sparse local changes, matched excess is substantially more informative than global top-k, without knowing feature location. Source motivated by cross-lane work on local AA/provenance and bounds.

## Reproduce

Python NumPy/SciPy; actual execution via cloud CPU in memory. Retrieve official licensed FLIP api from exact pinned URL (verify blob SHA in script, no vendored source), then:
```sh
python audit.py --flip-api /path/to/pinned/flip_api.py > results.json
python challenge.py > challenge-results.json
python matched_excess.py > matched-excess-results.json
python audit.py --preview dense-comparison.png
```
Optional without FLIP runs all other metrics. Preview writes fixed tone-map visual panels for two adjacent frames, names printed in order. Use unmodified full official LDR/HDR FLIP and VideoVDP separately on actual hardware captures. For same-scene engine acceptance, exact reference should be high-sample real rerender (not another approximate output), fixed resolution/tonemap/jitter/exposure, identical poses and lighting/camera timings; include hero closeup, dense party combat, silhouettes/hair, grazing specular, temporal pop, UI/cuts, disocclusion. Compare frame sequence plus spatial difference maps, author semantic masks only where supplied, and matched local excess; record known omissions and request visual review when bounds fail. Keep independent frame time, memory, artifacts and quality data; don't collapse to weighted scalar or promise perceptual superiority. Actual PC visual/temporal capture and human assessment remain pending.
