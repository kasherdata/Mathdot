# Projective motion frame reconstruction and certified specialist visibility/shading

**Disposition: optional research, live integration HOLD.** F64 CPU synthetic images, no GPU, runtime changes or production defaults. Promising inexpensive motion-ratio correction where homogeneous path and identity are known, a more costly exact-geometry specialist, and several important negative controls. This is not an implementation of FSR/DLSS, optical flow or a generic replacement for them.

## Sources and actual engine boundary

Base 80acbce3de5f80060be41e9946275293a84d410a; confirmed same source blobs on this branch:
- servers/rendering/renderer_rd/shaders/forward_clustered/scene_forward_clustered.glsl: d001bd4c55423da97066524ae892c890f3f6e7e7
- servers/rendering/renderer_rd/storage_rd/render_scene_buffers_rd.cpp: cb04f3331f951e0e781725ea5c4fcde85a0eae8e
- servers/rendering/renderer_rd/forward_clustered/render_forward_clustered.cpp: c81df527047daf392f6e786eddb7ea2c8e8ea76e

Forward+ scene_forward_clustered.glsl:811 and 854 already evaluate previous and current vertex shaders with corresponding transforms/time; 3265–3271 divides screen positions by homogeneous w, subtracts respective jitter and emits only 2D UV delta. render_scene_buffers_rd.cpp:867–869 uses R16G16_SFLOAT velocity. Forward+ color/depth/velocity resolve paths at render_forward_clustered.cpp:2678–2700. Thus homogeneous endpoint w values exist transiently for a rendered surface, not persisted in the general velocity texture. They do not prove the between-frame animation or visibility path. Additional opposite-direction flow/ratio for earlier observed pixels, exact identity and actual brightness history are not guaranteed by this buffer. Resolved colors crossing multiple objects cannot serve as pure primitive samples. User's FSR4 D3D12 plugin not inspected/modified; any additional metadata would need a separately owned interpolation path or documented integration API.

Strong public primary references: [AMD FidelityFX Frame Interpolation 1.1.3](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/frame-interpolation/) constructs estimated intermediate depth, engine and optical-flow vector fields, per-direction disocclusion masks and inpainting; [FSR3](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/super-resolution-interpolation/), [AMD GDC2023 developer presentation](https://gpuopen.com/news/gdc-2023-fidelityfx-sdk-fsr3/) explicitly identifies nonlinear screen-motion interpolation as difficult. [NVIDIA DLSS4 research](https://research.nvidia.com/labs/adlr/projects/dlss4/) documents nonlinear/large displacements, imperfect engine velocities for reflection/specular/UI; [AMD FSR Frame Generation](https://gpuopen.com/amd-fsr-framegeneration/) uses learned motion and appearance models. These are stronger real systems than this independent synthetic prototype; no claim of reproducing or outperforming those products. Existing public reprojection/geometry methods are acknowledged, novelty only candidate mathematical guard/combinations.

## 1. Exact projective trajectory under a known linear homogeneous path

Let homogeneous endpoints H_i=(X_i,Y_i,W_i) for the same material point, W_i>0. For H(t)=(1−t)H_0+tH_1, divide by W(t) to project. If p_i=(X_i,Y_i)/W_i (including screen scale), then

    p(t) = p_0 + α(p_1−p_0)
    α = t W_1/[(1−t) W_0 + t W_1]
    p(t)−[(1−t)p_0+t p_1] = t(1−t)(W_1−W_0)(p_1−p_0)/W(t).

Equivalently use positive ratio rho=W_1/W_0. Orthographic/constant w gives α=t, exactly unchanged. Actual perspective rigid translation with fixed linear projection is within scope; general animated camera/skin/morph/rotation/vertex shader, projection changes and near-clip crossings are not proven by endpoints. Do not infer linearity from small velocity or endpoint equality. A path returning to its start can move arbitrarily in between without independent path bounds.

### Cheap source-splat specialist

If actual source-pixel correspondence and paired w exist, compute α via one ratio, one divide and scalar multiplication, change displacement fraction and use appropriate intermediate depth (view depth linear only in modeled fixed-camera path). Current velocity payload already produces both w in its shader. Possible extra R16F ratio per endpoint, 2 bytes/pixel (4 extra if velocity expanded to RGBA16F); 4K one endpoint ~16.6 MB, two ~33.2 MB before scratch/alignment. Additional reverse mapping/identity/validity metadata and dispatch costs must be counted. No lookup of prior depth for unrelated occluder: if deriving paired w from depth at projected endpoint, require same material sample identity and bounded reconstruction error; otherwise refuse. Previous source needs *forward* counterpart data (not available automatically from current backward velocity). Ratio may instead be provided by prior geometry/replay with proven mapping. Do not claim extra metadata is free.

For relative ratio rounding r_hat=r(1+eps), alpha_hat−alpha = eps*alpha*(1−alpha)/(1+eps*alpha), hence |δα|<=|eps|/[4(1−|eps|)]. Normal binary16 round-to-nearest eps<=2^-11 gives <=0.00012213 times endpoint displacement (before arithmetic and motion errors); 1000 px may already be ~0.122px. Reject subnormal/overflow, nonfinite, incompatible clip/viewport, unknown path and uncertain depth. The half model approximates normal half quantization (ties not tested, no hardware).

### Whole-triangle mathematical selector

For barycentric b=(b0,b1,b2) on a triangle, X_i and W_i are affine in b. Screen displacement numerator N=X_1 W_0−X_0 W_1 is vector quadratic, denominator D=W_0 W_1. Expansion in degree-2 barycentric Bernstein basis B_β, coefficients:
N_jk = (X1_j W0_k+X1_k W0_j−X0_j W1_k−X0_k W1_j)/2;
D_jk=(W0_j W1_k+W0_k W1_j)/2.
The coarse bound uses max||N_jk|| / (min W0 min W1), times t(1−t)max|W1−W0| / min W(t).

Tighter: complete trajectory error rational degree 3, numerator t(1−t)(W1−W0)N, denominator W(t)D. For |γ|=3, combine coefficients over i with γ_i>0 using weight γ_i/3 times linear coefficient i × quadratic coefficient γ−e_i. Every denominator coefficient positive if all w positive. Rational function is convex combination of ten coefficient ratios; max vector norm × screen scale bounds **all** material point trajectory errors, mathematically, without sampling. Need outward rounded machine arithmetic and independently supplied path. This certificate is trajectory error only, not guarantee of fractional frame visibility.

Known constant-axis constant-angular-speed rigid pivoting around linear translation: chord error ≤ δ=t(1−t) θ² r/2 for point distance r from axis (second derivative bound), using max vertex r. Any authored twice differentiable Euclidean path with certified acceleration M has analogous t(1−t)M/2 chord error. For chord P and true P+d, ||d||≤δ, fixed focal F, projection displacement bounded by F δ sqrt(1+||P_xy/P_z||²)/(minZ−δ) if positive denominator. Triangle max projected normalized radius attained conservatively via vertices (positive projective weights). Add this to projective chord error. If animation path unknown, cannot use rotation angle between endpoints as bound without path constraint.

9,000 triangles × 90 random material points, 810,000 queries: zero observed violations, exact formula vs direct projective difference <=2.36e−14 pixels. .25px eligibility:
| family | coarse bound | rational Bernstein | sampled oracle (not proof) |
|---|---:|---:|---:|
| flat | 1800 | 1800 | 1800 |
| gentle | 1800 | 1800 | 1800 |
| moderate | 1431 | 1523 | 1654 |
| hard | 244 | 291 | 491 |
| rotation | 556 | 566 | 718 |
Per family 1,800. Moderate mean coarse .164px, rational .143, sampled max .102. Hard 1.655/1.411/.905; rotation 1.339/1.244/.671. Count 6 quadratic pair coefficients and 10 cubic combinations per triangle/time, ideally only for eligible bins not blanket compute. Choose normal linear route only on conservatively small trajectory error; exact homogeneous route for authored linear path where needed; if no valid path or clip domain retain ordinary interpolation. Even a .25px bound can cross a silhouette, so visibility cannot be certified by trajectory tolerance alone. To prove coverage with bounded projected vertex uncertainty, use conservative inner/outer polygon support and independently bounded depth (see existing multi-edge AA research). In ambiguous pixels genuinely replay geometry, independently validate metadata or hold.

## 2. Actual synthetic render comparison (geometry replay oracle, not equivalent cost)

72×54 pixel images; point sampled ground truth from exact intermediate projection, nearest opaque surface and analytic scalar texture, no antialiasing hidden in ground truth. 10 seeded scenes per family, t=.25/.5/.75. Solid triangles, thin opaque ribbon-like triangles, mutually occluding moving/depth-crossing scenes, rotated and quadratic vertex-deformation controls. Linear-screen comparator is deliberately strong: inverse material correspondence via iterative Newton solve of interpolated projected endpoint motion for each material point, exact supplied endpoint geometry/visibility test, depth priority, two source images same-ID 2×2 bilinear taps. It still requires oracle complete candidates, not actual FSR. Linear-world uses exact rational clip path for per-vertex straight interpolation, intermediate raster/no lighting. Known-pose uses actual authored time-varying positions (constant rotation or quadratic vertex trajectory). Two endpoint same-ID source taps, exact source-point visibility, source color mix; no newly rendered color on holes, nearest fallback for common test. Prior raster source is point sampled; resolved multi-surface color is invalid. Separate changing-light refusal deliberately uses nearest fallback for guarded variants, comparator ungated: not equal guard, but demonstrates inappropriate nearest fallback cost.

816,480 pixel-times including deformation family:
| family | nearest | crossfade | strong screen-linear | exact chord | known pose |
|---|---:|---:|---:|---:|---:|
| translation | .12951 | .11009 | .02438 | .02438 | .02438 |
| perspective | .15457 | .13147 | .09292 | .04152 | .04152 |
| rotation | .14489 | .12328 | .07105 | .04706 | .03781 |
| occluders | .15318 | .13344 | .09220 | .05358 | .05358 |
| thin ribbons | .12078 | .10805 | .08154 | .04651 | .04651 |
| nonlinear deformation (extra authored quadratic position term per vertex) | .14155 | .12478 | .12719 | .12737 | .04337 |
| changing light (guarded nearest fallback vs ungated screen baseline) | .12703 | .10991 | .06682 | .08478 | .08341 |

RMS luma [0,1]; perspective ~55.3% lower with exact chord vs screen-linear; occlusion ~42%; rotation true pose ~47%; known curved deformation ~66%. Thin ribbons geometry-only RMS still .167, so hold general thin/alpha hair. Geometry-only truth excludes background errors; both source unseen holes remain; actual current ID for geometry-only candidate is known by full geometry, but fallback nearest may have wrong ID. Perspective actual wrong IDs 7,138->1,871; occluders 7,375->2,795; source reads ~1.7 endpoint estimates per pixel (each up to four taps). Deformation extra control points are not known from positions alone. Full raster replay means actual scene triangles and position evaluation, expensive for dense game, especially both endpoint IDs and unobserved surfaces. It is a *quality ceiling/optional selected geometry* not claimed same cost as standard frame interpolation. 

## 3. Equal source-splat nominal work comparison

Practical simpler 2-source *forward scatter* comparison, exact correspondence and endpoint depth pair supplied for both source directions (oracle metadata). Each visible source sample scatters to four neighboring target pixel centers with same bilinear weight, actual source intensity, predicted z priority, accumulate per ID and choose nearest candidate with support>=.25; no exact intermediate visibility, no covered/disoccluded surface invention. If no group, nearest fallback. Same nominal 2 source pixels per output and ≤8 contributions, observed 2.3–4.25 contributions per output. No GPU atomics/sorting measured. Actual implementation would need bounded priority/group storage and splat coverage correctness. 583,200 pixel-times:
| family | linear screen | ratio | model half ratio | supplied exact pose |
|---|---:|---:|---:|---:|
| translation | .05450 | .05450 | .05450 | .05450 |
| perspective | .08309 | .07261 | .07263 | .07261 |
| rotation | .07013 | .06428 | .06426 | .06548 |
| occluders | .10366 | .08259 | .08260 | .08259 |
| thin ribbons | .09201 | .08187 | .08189 | .08187 |

Perspective ~12.6% and overlap ~20.3% lower error; wrong IDs respectively 5735->4479 and 9157->6457. Holes increase slightly, not fixed. Known rotation pose improves geometry-only signal vs chord but worse global error; sparse visibility dominates. No unsupported rotation use despite observed chord improvement. Thin ribbons foreground error .203 remains poor. Even exact forward point transport cannot guarantee coverage of thin triangles unseen at both endpoint sample lattices. Ordinary endpoint-nearest fallback here is merely explicit control; real standard FSR interpolation/inpainting likely stronger. Keep standard fallback and validate quality in native implementation. No claim better than public learned methods.

## 4. Source color: perspective-correct positive taps, no unobserved shading

Given exact visible intermediate primitive and barycentric material location b, endpoint image tap color from actual same primitive ID at known material coordinate b_i. Use author-certified derivative bounds in material domain: |f_u|≤L_u, |f_v|≤L_v, gives interval f_i +/- (L_u|u_i−u|+L_v|v_i−v|). Intersect actual endpoint intervals only when shading is invariant over both frames (lighting, material and view/procedural animation stable or independent temporal error bound). Broad scalar [0,1] in test. No source taps gives broad interval, refuse correction. In actual game general dynamic specular/reflections/fog/shadows lack these bounds; fallback. 

Stronger near-affine material: nonnegative weights reproducing target material point exactly, sum_i ω_i b_i=b, give |sum ω_i f_i−f(b)|≤ H/2 sum ω_i||b_i−b||² for known material-space Hessian bound H on convex neighborhood. Brute search among up to eight source taps using ≤3 points; cost average 26–40 candidate triangles in ordinary scenes, not cheap. Fast exact alternative for four same-ID *pure* endpoint taps:
screen bilinear weights λ satisfy Σλ_i p_screen_i=p_screen_target. Perspective inverse mapping on same triangle gives material weights **ω_i=(λ_i/z_i)/Σ(λ_j/z_j)** for positive view-depth z_i. This is a direct homogeneous change of measure; centroid/affine material consistency exact without joint search, no extra color taps (need actual tap depths and material coords or equivalent bound). Intersect both valid endpoint moment intervals, plus Lipschitz bounds. A point at hidden source location is not directly shaded; the test explicitly requires endpoint point visibility before gathering nearby taps. A sample from other triangle or mixed MSAA surface is not a valid tap even if object ID matches. Real material identity must distinguish primitive, texture chart, morph and discontinuities. A bounded radiance error doesn't certify geometric silhouette/coverage.

114,990 actual intermediate geometry pixel samples in independent seeded experiment. Analytic bounded nonlinear sinusoidal material f=.36..64 + .12 sin(24u+6v)+.065 cos(16v−8u)+.15(u−v); no clamp activation, Lu=3.55,Lv=1.91,H=94.24. Ground truth independent evaluation. All observed Lipschitz, joint moment and fast moment bounds hold; fast material reproduction residual <=6.1e−15. At fixed radiance half-width .04:
| family | n | Lipschitz accepts | fast accepts | joint triangle accepts | base exact geometry / fast hybrid RMS |
|---|---:|---:|---:|---:|---:|
| translation | 25049 | 17838 | 20227 | 22237 | .02245/.02122 |
| perspective | 27348 | 20051 | 22339 | 24009 | .01903/.01753 |
| rotation | 26121 | 18625 | 21266 | 22827 | .02071/.01874 |
| occluders | 31482 | 19635 | 23689 | 25866 | .04033/.03953 |
| hair-like | 4990 | 215 | 215 | 235 | .16439/.16369 |

Brute joint slightly better but ~34.5 search triples per perspective pixel; fast no search and modest 7.9% RMS gain after geometry itself. Means 5.59–6.83 same-ID taps for ordinary geometry, overall cap eight. Hair-like insufficient valid taps, HOLD. For actual texture-space derivative bound account UV transform, interpolation, bilinear/mip footprint and texel content, color space, exposure and lighting; cannot silently infer from sample contrast. Positive radiance bounds for arbitrary RGB/HDR need channel-wise valid radiance limits and temporal changes. Synthetic thresholds are not native defaults.

## 5. Claude implementation experiments (separate from this branch)

- First test optional ratio metadata with actually owned interpolation code: current/previous homogeneous W before discard, valid path mode and same material correspondence, positive finite W. Keep existing native motion vectors semantics and UI/AA. If using R16F, account quantization plus endpoint velocity/depth, precision, jitter, perspective, clip changes and actual packed read/write. Benchmark depth-only geometry reraster only as a separate higher-quality optional mode. Do not insert into proprietary FG without documented interface.
- Same-scene screenshots/video at true intermediate rerender reference, synthetic large zoom/dolly, character motion, rotating prop, morph/bone curved limb, overlapping guards, dynamic specular/particles/transparency/UI, offscreen/disocclusion, hidden-both-endpoints and near clip, and actual stylized ARPG densely populated scene. Compare public native FG/optical flow as supported at fixed base rate and same resolution, equal depth collision, adaptive ratio vs unmodified, calibration and time. Report temporal error and edge trails, holes, wrong identity, frame generation overhead, source/dest bandwidth, VRAM, pacing/input latency. A renderer may spend more on optional quality, but do not infer FPS improvement from these operation counts.
- Ratio changes trajectory only; no proof of visibility. If complete geometry absent, no certified actual silhouette; if supplied geometry and verified intermediate visibility, optional bound+shade tap path. Actual geometric replay cost and candidate completeness need real measurements. Fallback remains ordinary pipeline (not the nearest-only control), reset on scene cuts and unknown paths. Preserve genuine missing-data flags, never invent unobserved appearance.
- No production change recommended until PC test. Research wrappers reproducible: `node experiment.mjs > run.json`; independently seeded hosted V8 F64 components executed, combined wrapper syntax checked. No GPU/PC/native/engine changes. 
