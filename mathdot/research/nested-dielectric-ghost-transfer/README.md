# Nested dielectric ghost transfer — research candidate, not engine patch

Source baseline Mathdot 80acbce3de5f80060be41e9946275293a84d410a. Existing screen refraction in scene/resources/material.cpp:1791–1826 is a different single screen-space path. This proposal is for optional authored ideal dielectric transmission, not a change to WATER, RT-REFLECTIONS, GI-FINAL-GATHER or any active production work. All scenes and numerical code here are original synthetic research. No GPU timing, actual engine rendering, renderer integration or novel-theorem claim.

## Literature and model
* Schmidt & Budge, *Simple Nested Dielectrics in Ray Traced Images* (2002): https://escholarship.org/content/qt9h83s3m0/qt9h83s3m0_noSplash_693fb7df0433335e068723e435d6a371.pdf
* Arnold nested material priority semantics: https://help.autodesk.com/cloudhelp/ENU/AR-Core/files/ac-shading/ac-surface-shaders/ac-standard-surface/ac-transmission/arnold_user_guide_ac_transmission_ac_nested_dielectrics_html.html
* PBRT, recursive ray transport: https://www.pbr-book.org/3ed-2018/Introduction/Photorealistic_Rendering_and_the_Ray-Tracing_Algorithm
* Jakob et al., layered scattering adding-doubling: https://www.mitsuba-renderer.org/~wenzel/papers/layered.pdf

All ideal paths follow Snell and unpolarized Fresnel power, use Beer absorption per channel and propagate reduced radiance L/n² (camera and external media air in general tests). No coherence, polarization, rough dielectric BSDF, dispersion, volume in-scattering, or real-scene radiance bounds inferred. Explicit authored priority resolves overlaps, not physical mixing. Infinite mirror loops do not license discarding unresolved positive energy; only closed nonemissive classes proven unable to reach a terminal are zero for this linear boundary-value model.

## A. Nested nonconvex geometry: deterministic bounded split + stochastic residual
In original shell/union/overlap/high-IOR scenes with moving camera, inner spheres and opaque background sphere/plane, each ray has nonnegative vector throughput w. If terminal reduced radiance is bounded componentwise B (here B=4), the accumulated terminal sum L and unfinished frontier (including capped/invalid rays) give L_true in [L,L+sum(w*B)]. Absorption and Fresnel split ensure energy nonincrease. This is an ideal path-model bound conditional on correct intersections, material priority and known radiance bound. Use largest throughput first; stratified residual path sampling can improve the estimate, optionally clamp to the interval (biased but bounded). RTX/wavefront scheduling cost and priority queues are unmeasured; no arbitrary on/offscreen information inferred.

1,536 pixels, 2 moving frames ×4 scenes, 16×12; reference best-first up to 4096 ray events and independent membership recomputation, plus 96 breadth-first controls with zero observed interval conflicts. Fresnel split error ≤1.12e-16, throughput accounting ≤3.78e-15. Qualified reference means unresolved max component ≤.01; 27 hard pixels excluded only from qualified metric (overlap 5, highIOR 22). Unresolved reference can be as large as .229. First script's invalid count combines depth cap and geometric invalid; independent 768-pixel cap-control explicitly separates them: zero geometry invalid, 100 overlap and 984 highIOR capped ray events, 15 highIOR reference pixels still >.01. No blanket convergence claim. Full log retains all cases.

Qualified max-channel RMS vs lower reference, with average ray events in parentheses (all-pixel cost):
|Scene|Greedy 32|8 stochastic paths|Greedy32 +2 residual paths|Adaptive ≤128|
|---|---:|---:|---:|---:|
|Shell|.00939 (22.72)|.05561 (31.13)|.00289 (27.86)|.00134 (37.57)|
|Ornament|.00294 (18.64)|.03621 (24.67)|.00107 (22.76)|.00060 (19.42)|
|Overlap|.00146 (16.82)|.02695 (21.58)|.00047 (23.04)|.00052 (13.73)|
|High IOR|.01420 (20.62)|.06311 (36.78)|.00690 (30.83)|.00282 (71.74)|

These are average event-cost curves, not matched hard per-pixel budgets or GPU FPS. Adaptive .01 accepted 341/381/379/196 of 384 respectively, no observed interval conflicts. Finite stochastic depth cap biases estimator; no Russian roulette performance claim. The 768-pixel clamp control found no difference on its sampled residuals and no interval conflicts. Single-layer refraction ignores later boundaries and gives RMS .35–.53; straight Beer plus first reflection .36–.49; neither is a full weighted blended OIT implementation (ordinary OIT does not solve nested ray bending). Independent geometric membership uses fixed epsilon and is not a robust exact-predicate CSG library.

## B. Parallel layers: finite-state all-order transfer with lateral ghosts
For infinite parallel homogeneous interfaces, conserved p=n sin(theta); state records layer and travel direction. Each transition carries nonnegative Fresnel×Beer weight w and lateral shift l=d tan(theta). Terminal side and shift represent a background lookup. If a state cannot reach an emitting terminal, contribution is zero; for reachable transient states solve (I-Q) using the transition matrix. Moments M_k satisfy
(I-Q) M_k = b_k + sum_edges w sum_{j<k} binom(k,j) l^(k-j) M_j.
For frequency omega, solve complex (I-Q_omega) H=b_omega with Q_omega=w exp(i omega l). This is the independent analytic all-order reference for authored trigonometric backgrounds. No spatial invariance for curved/nonparallel layers, finite edges or unknown occlusion. Three internally trapped cases yield zero terminal transfer, partial TIR exits only through available side. 26 angle-stack combinations; explicit up-to-20,000-path independent intervals contain reference in tested cases; high-grazing residual up to .0325, solve residual around 1.3e-10, inverse norm proxy ~15.42, not outward FP certification.

Positive two-node Gaussian moment quadrature: for central moments v,m3,m4 use roots of y²-(m3/v)y-v and positive mean-matching weights. Fourth derivative error ≤ W sup|f''''|/24 (m4-m3²/v-v²), or single-node second derivative when variance tiny. This is useful at smooth low frequencies; high-angle/fine patterns often refuse. Direct nearest-bin displacement quantization also tested: valid Lipschitz path error envelope but frequently worse than top-K explicit ghosts at matched texture taps.

## C. Moment-bearing ghost bins — main candidate
Discretize only the displacement *index*, not the true displacement used for sampling. Zero-bin transition submatrix Q0 is solved algebraically at each bin; positive-index transitions advance causally. Carry exact path weight W, first S1 and second S2 actual displacement moments per state, color and bin. Transition updates S1+=w(S1+lW), S2+=w(S2+2lS1+l²W); zero-index system uses the same I-Q0^T for each order, with lower moments already solved. Terminals include their actual shifts. Finite bin horizon leaves tail mass = known total terminal weight minus represented mass.

At each side/bin one shared RGB centroid m=sum_c S1_c / sum_c W_c. Per-channel error from a single texture fetch at x+m bounded by
L1 |S1_c-W_c m| + (L2/2)(S2_c-2m S1_c+W_c m²) + tail_weight * max_texture,
summing first two terms over bins. L1/L2 are certified derivative envelopes for terminal background. This follows directly from Taylor's theorem and nonnegative path weights, no need equal RGB absorptions. No extra nearest-bin phase term. Multiple bins permit adaptive higher quality without enumerating all individual internal bounces.

69 stack-angle/mode cases at K=31 configured bins: 57 accepted at error bound .005, 62 had smaller RMS than strong explicit exact-path merged top-K with same actual RGB tap count, zero numerical bound violations observed, largest actual accepted error .000719. Examples:
|Case|Actual taps|Moment-bin RMS|Explicit top-K RMS|Bound|
|---|---:|---:|---:|---:|
|Multilayer p=.98 smooth|30|.0000682|.00510|.00106|
|Multilayer p=.999 smooth|31|.000436|.01613|.004283|
|Grazing stack p=.98 medium|30|.000353|.008664|.001822|
|Multilayer p=.88 fine|29|.0000472|.000248|see log|
High-frequency/extreme grazing often refuses; some sparse thick/partial-TIR path examples prefer simple exact ghost lists. A single pane has geometric-series solutions and doesn't merit matrix overhead. Top-K comparator merges equal shifts from large finite explicit enumeration; grazing enumeration may be incomplete and is explicitly logged. Matrix factorization, bin storage, direction quantization, cache invalidation and texture derivative metadata cost real work; per-pixel matrix solve is unlikely worthwhile. Authored static parallel stacks could precompute tables by angle; a conservative angle-interpolation error is separate future work.

Negative control: place hard opaque strip on terminal backplane aligned with dominant ghost. Unblocked transport differs by up to .105 in red, .082 green, .060 blue at p=.98; explicit residual <.00018. Smooth bound no longer applies across visibility discontinuity. General ray tree is fallback. Curved objects, glass edge, disocclusions, unknown lighting/histories, high gradient and nonparallel geometry refuse planar table; finite precision cancellation can make variance slightly negative, so real implementation needs conservative nonnegative stable accumulation and residual/outward margins before claiming certification. No shader or integration proposed here.

All scripts use deterministic JavaScript Float64; run each with Node 20+ (plain .mjs, no dependencies). Individual JSON logs are exact outputs. Baseline single-layer and stochastic tests are synthetic, not native Godot, Unreal, commercial renderer, or actual GPU. Author quality tier is optional. Recommendation: research-stage GO for explicit homogeneous parallel slabs (e.g. multilayer gallery glass, lens plates), general path splitting worth a GPU study after integration planning; HOLD production defaults and arbitrary glass scenes.
