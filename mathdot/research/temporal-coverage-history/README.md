# Exact authored coverage transport for temporal antialiasing: specialist HOLD

Pure cloud CPU research. No native shader changes, GPU/PC execution, proprietary frame-generation integration or general performance claim. Mathdot base 80acbce3. Cloud Claude board refreshed before resumed work; TAA unclaimed. This study intentionally compares a strong direct-current reconstruction, not merely conventional TAA, and uses matched-location spatial/temporal excess to detect hidden regressions.

## Native and primary reference boundary

Actual current `servers/rendering/renderer_rd/shaders/effects/taa_resolve.glsl` blob94bc126d: 9 physical Catmull-Rom history texture samples equivalent to 4×4 logical footprint, 3×3 shared current color/depth, closest-depth velocity only for dynamic variance box, actual current velocity reprojects history; 1/16 initial current weight, prior velocity discrepancy and screen-outside factors; Reinhard blend and inverse; luminance-dependent current weight. `effects/taa.cpp` blob9125301c sets variance dynamic clamp .75–1, resolution-based, previous velocity threshold2.5 pixel, stores history and prior velocity. Existing native buffers have no general exact two-surface coverage, stable surface/material IDs or lighting revision. The CPU native-mode implements these source formulas for this small fixture, with clamp-edge and intended descending smoothstep (actual reversed GLSL smoothstep edge behavior not hardware asserted). Native dynamic variance is resolution-dependent, fixture 96×64 uses actual small dimensions; broader fixed-variance comparator reduces overdependence on this. No native execution.

Primary public references: [Yang/Liu/Salvi, A Survey of Temporal Antialiasing Techniques](https://research.nvidia.com/labs/rtr/publication/yang2020survey/) (history accumulation/validation, fractional resampling blur, color-vs-geometry confidence, temporal shading changes, thin detail clipping); [Playdead Temporal Reprojection AA](https://github.com/playdeadgames/temporal) (neighborhood clipping); [Salvi, temporal supersampling](https://developer.download.nvidia.com/gameworks/events/GDC2016/msalvi_temporal_supersampling.pdf) (variance clipping). Established depth/ID and coverage validation are prior art. Independent contribution here is a simple affine mixture transport and conservative correction-cost guard, not a claim of new general TAA.

## Mathematical model and qualification

For two **known** stable opaque surface layers with true locally constant RGB F,B, a resolved history sample with effective foreground mixture coefficient a_h has

    H = a_h F + (1-a_h) B + e_h.

If the target pixel's actual area coverage is a_t and current same-layer shade estimates are Fhat,Bhat,

    H_c = H + (a_t-a_h)(Fhat-Bhat).

Then H_c−[a_t F+(1-a_t)B] = e_h + (a_t-a_h)(δ_F−δ_B), where δ_F=Fhat−F and δ_B=Bhat−B. Positive bilinear history interpolation preserves affine mixture with same interpolated coverage coefficient, provided every nonzero support tap contains **only those same stable surface/material revisions**. This fixes mixture transport, not geometry visibility estimation or arbitrary old lighting. Negative Catmull weights not used by candidate; native baseline retains them.

For noiseless locally constant layers, direct current D=a_t Fhat+(1−a_t)Bhat is already exact when both layer samples are available. Extra history is unnecessary. For independently noisy samples of known stationary true layer color, D may fluctuate. Blend corrected history and D, not raw jitter point: because both now have same target coefficient a_t, their output effective mixture is exactly a_t despite residual noise. Prior target coverage can serve as history coefficient in this qualified path (no need separate recursively blended scalar beyond stored previous geometry coverage). Initial/invalid/reset history uses direct current and known coefficient. This still requires stable validity and source pair/revision. If fallback changed the mixture, it must mark history invalid; no hidden exactness. If both current layer estimates not available in actual 3×3 neighborhood, unknown chart/provenance, >2 layers, missing revision/clip/motion, or unsupported source history support, refuse or reset. Geometry cannot prove shader stability; dynamic lighting/specular/reflections/hair transparency generally outside scope. No inferred unobserved color.

If per-channel contrast estimate error bounds |δ_F|,|δ_B|≤η are independently valid, the contribution to correction from uncertain contrast is ≤2η|a_t−a_h|. With history weight w, its *added* contribution ≤2η|Δa|w. Therefore w≤τ/max(2η|Δa|,ε) conservatively limits this term, not total accumulated history error e_h or current estimate error. Additional newly visible layer (positive current coverage but zero previous effective fraction) reset: w=0. This is the optional independent `risk.py` sensitivity, not a general adaptive TAA theorem. Use actual uncertainty metadata; ordinary image sample contrast cannot prove bound.

R8 coefficient quantization in a two-layer pair has absolute error ≤0.5/255 per source coefficient and target coefficient; positive interpolation cannot amplify it, correction uncertainty ≤(1/255)||F−B|| before FP arithmetic and geometry/identity errors. No claim R8 certifies exact coverage itself. Multiple layers require different model and are refused.

## Reproducible scene and matched comparisons

Actual CPU execution 7 families ×2 seeded subpixel offsets ×24 frames ×96×64 =2,064,384 pixel-times per mode. 10 modes, same one jittered shade/pixel/frame, 16-phase Halton sequence, same actual previous motion per sample. Axis-aligned analytic rectangles: area intersection with pixel exactly, nearer overlap subtraction with 2 opaque surfaces plus backdrop; exact depth ordering and visible layer fraction. Reference for flat/lighting/noise is direct analytical linear mixture, textured portrait and stationary scene 16×16 spatial supersampling. Not arbitrary native meshes, no AA edge prediction beyond actual oracle geometry. Noise true target remains static flat colors, current shades independent uniform per channel ±.055; not a real stochastic renderer, no light transport claim.

- none: raw current shade.
- native: source-matched CPU Catmull variance+Reinhard and velocity/disocclusion factors.
- variance: stronger fixed1.25 variance Catmull+Reinhard.
- geometry: same with exact current ID/revision compared previous reprojected center; hard mismatch reset.
- bilinear: same fixed variance and ID/revision reset, positive four logical history taps, linear blend matched candidate.
- uncorrected and candidate: same known two-layer metadata, support/reset choices; history mix uncorrected vs affine corrected, then raw current point. Mechanism control, not final preferred.
- direct: strongest same-current-neighborhood + supplied exact geometry coverage, actual observed per-layer mean, no extra shades, history baseline fallback; initializes exact where qualified.
- direct_temporal_uncorrected: same direct current estimator, four bilinear taps and validity/reset as corrected, but no coverage correction (actual effective coefficient tracked).
- direct_temporal: corrected history+direct current, same logical taps as prior two; direct reset when support/revision unavailable. Stable shape and known sample colors used only in explicitly flat eligible families.

All variants are isolated CPU models. Ineligible textured portrait/stationary paths are bit-identical to matched bilinear control (not bit-identical to native, which is better there). Real integration must preserve native selected fallback, not replace with bilinear globally. The code computes ordinary and candidate branch samples separately for clarity; a native implementation could reuse same four color taps, no measured optimization.

Two-seed global linear RMS and fixed display temporal residual RMS (history errors, not raw motion change); actual full array receipts split by family:
| Family | native linear / temporal | fixed variance | direct-current | corrected direct-history |
|---|---:|---:|---:|---:|
| flat | .02187/.01063 | .02467/.01133 | ~0/~0 | ~0/~0 |
| thin | .01533/.00761 | .01501/.00750 | .01116/.00750 | .01116/.00750 |
| overlap | .02502/.01311 | .03001/.01437 | .00391/.00269 | .00391/.00269 |
| lighting known revision | .01432/.00656 | .01554/.00674 | ~0/~0 | ~0/~0 |
| noise independent | .02815/.01356 | .03308/.01447 | .01127/.01017 | .00723/.00236 |
| portrait textured | .03082/.01500 | .03284/.01530 | .03206/.01991 | same as bilinear |
| stationary texture | .04351/.00748 | .03806/.00646 | .04579/.02304 | same as bilinear |

Direct current wins or ties temporal for all noiseless qualified scenes without history work. Thin source sometimes absent from all available current samples; even actual geometry cannot infer its unobserved color and result remains wrong. Flat and known sudden lighting exact to F64 arithmetic; state-color mixture residual ≤4e−16 in stable noiseless support. Overlap triple/unknown source guard refuses some pixels; direct and corrected exact tie including fallback, not complete correctness. Correlated real material detail not captured; native/strong variance wins textured. Uncorrected direct-history strongly worse near translating mixture: noise .03213 linear/.01573 temporal, overlap .02952/.01494. Correction matters relative to ordinary accumulation, but only where actual geometry and layer data exist.

Independent noise: corrected direct-history ~35.8% lower linear RMS and 76.8% lower temporal RMS than direct current, but disocclusion **worsens 26.4%** (.010745 vs .008499), and exact matched-region spatial/temporal excess at k=1 up to .03865/.04247 display-code RMS (prior perceptual/motion acceptance branch). High global gains therefore do not qualify a universal improvement. Contrast error guard with independently known bounded noise, all three preregistered budgets in risk.py:
| τ | Seed37 linear / temporal / disocclusion | Seed93 linear / temporal / disocclusion |
|---|---:|---:|
| none | .007272/.002651/.010405 | .007192/.002016/.011075 |
| .005 | .007181/.002901/.008195 | .006988/.002298/.008178 |
| .010 | .007101/.002792/.007926 | .006905/.002160/.007983 |
| .020 | .007067/.002718/.007612 | .006872/.002072/.007828 |

All three improve disocclusion over same direct baseline at both seeds, and maintain large temporal/RMS benefit; .02 gives about 38% lower RMS, 76% lower temporal, 9% lower disocclusion on this small test. 2,996/2,951 risk-limited accepted pixels across 23 frames per seed at .02. **Worst matched local excess remains .03865 spatial/.04247 temporal**, not a pass under .02 illustrative local review level. No selecting a universal τ from these tests. Risk budget only bounds added contrast uncertainty, not all local noise. A prototype quality reviewer should inspect exact locations and motion, not trust global scores.

## Negative controls, qualification costs

`challenge.py` independent:
- known abrupt lighting revision: exact direct/reset; unknown explicit refusal produces baseline output; unsafe falsely stable missing revision causes .0795/.0769 RMS, post-transition first4 frame RMS .1398/.1366, matched local spatial excess~.181. **Never infer unchanged shading from IDs/depth alone.**
- R8 simulated quantized/renormalized coverage max error .001959/.001950, noise metrics essentially unchanged, but no hardware sampler/metadata support demonstrated.
- persistent sample-correlated shading residual: global RMS only slightly improves (.02524/.02520 vs direct .02709/.02710); temporal regresses .001675/.001574 vs .001396/.001211 and disocclusion worsens. Independent noise assumption matters. Do not apply to textured specular history or unknown distribution.

Actual engine lacks exact two-layer current coverage and stable surface IDs/revisions. At4K one R16F fraction buffer15.82MiB and R32UI IDs31.64MiB, current+previous ~94.92MiB before validity/revision/depth or alignment. Four uncached history metadata taps at 6B/tap would be ~199MB/frame or31.9GB/s at160 frames/s, plus current 3×3 ID reads and writes/guide generation; effective cache unknown. Possible packed pair IDs and fraction need narrow stable identity ranges and no collision/revision alias, not implemented. Geometry exact area guides expensive general mesh, MSAA coverage not exact continuous area, native currently no such buffer. Candidate color taps 4 logical/one bilinear vs native9 hardware Catmull, not apples-to-apples cost because extra metadata and geometry. Actual frame rate unknown. Do not change general TAA, no native GPU claim. Only worthwhile if independently authored exact coverage or existing reconstruction path already provides reliable pair/coverage and stable noisy shading, cost paid for another feature.

## Reproduction and decision

```sh
OPENBLAS_NUM_THREADS=1 python experiment.py > complete-results.json
python challenge.py > challenge-results.json
python risk.py > risk-results.json
python experiment.py --preview /path/to/scratch/coverage-history
```
Actual CPU source and all final receipts rerun/archived after cloud interruption. Preview optional writes fixed comparison panels; no user PC, shader compilation, actual engine output or GPU. Regional excess from prior perceptual audit uses fixed matched locations and temporal residual differences, not subjective quality. Disocclusion mask may be empty in some families (reported zero not evidence of success); unknown lighting refusal and actual moving overlap must be retained. Synthetic authored rectangles and 16×16 reference not substitute for a real frame sequence.

**HOLD general TAA change.** Exact direct-current reconstruction is preferable when genuinely flat and noiseless. Optional future stationary independent-noise specialist only if exact local area, same-surface guide and valid shading revision already available, local quality improves and aggregate hardware costs justify it. For realistic materials, thin unseen detail, unknown light/flow, retain strong native history/other supported temporal reconstruction. No hidden surface or texture synthesis. Prior source/math evidence preserved, no runtime patch.
