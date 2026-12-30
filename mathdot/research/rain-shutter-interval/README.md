# Rain shutter intervals, all-order sphere optics and subpixel aperture coverage

Research-only, source baseline 80acbce3de5f80060be41e9946275293a84d410a. Cloud Claude board checked: rain/spray are explicitly outside WATER claim; no engine, user PC, main, shared or claimed paths modified. This is authored individual droplets, not atmosphere, cloud/fog, global reflections or fluid simulation. No measured GPU performance.

Primary public context: Garg & Nayar, [Photorealistic Rendering of Rain Streaks](https://cave.cs.columbia.edu/Statics/publications/pdfs/Garg_TOG06.pdf) and [Vision and Rain](https://www1.cs.columbia.edu/CAVE/publications/pdfs/Garg_IJCV07.pdf); [Time Interval Ray Tracing for Motion Blur](https://radiantflux.net/papers/tvcg17/); [Motion Blur Corner Cases](https://link.springer.com/chapter/10.1007/978-1-4842-7185-8_12). Prior published work on streak appearance databases, motion visibility and physically modeled refraction supplies context; no copied code or general novelty claim. These mathematical candidates specialize to explicitly authored geometry and known light/background.

## A. Exact translating ellipsoid shutter interval

A fixed-shape ellipsoid translated linearly during shutter t∈[0,1]. Scale into normalized sphere coordinates. Camera ray segment from o along d to known nearest opaque depth s_max becomes Q(t)-sD, Q(t)=Q0+tV. The unconstrained closest ray parameter is a+bt = Q(t)·D/(D·D). Split shutter at its crossings with 0 and s_max. In each interval nearest point clamp is fixed (start/end) or affine interior, hence squared distance to ray segment is a quadratic in t. Solve ≤1 and intersect with time range. This certifies pure geometric hit support in real arithmetic, stable root formula used with Float64, no outward numeric guarantee. Camera outside droplet, fixed orientation/shape, linear translation and known opaque depth. Changing silhouette shape, nonlinear trajectories, camera motion within shutter or moving occluder require separate proof. Samples outside interval are known background; condition physical optical samples on hit interval and multiply by exact coverage. For overlap with multiple droplets, this prototype refuses the whole pixel, not approximate order.

Each optical sample traces actual ray/ellipsoid, unpolarized Fresnel, Snell entry/exit, per-channel Beer absorption, explicit continued internal reflection until cap. Outgoing rays see known authored environment/plane/opaque spheres; no invented scene data. Positive path tail bounded by remaining throughput times known maximum5 (in model). Reference uses 128 bounces and two independent temporal samplers (48 sine-warp /96 midpoint). Tail averaged with quadrature weights is a sampled tail estimate, not a rigorous continuous time-integral enclosure. Ref qualifies only if both sample tail estimates and estimate disagreement ≤.003.

1,536 camera pixels, 20 authored moving droplets per cohort (spherical, fast ellipsoids, discontinuous checker background, slower larger ellipsoids), two poses. 1,025 empty, 119 multi-droplet refused, 392 single-droplet pixels. Minimum visible shutter fraction .000071. 2,352 explicit sample-time interval vs actual geometric intersections, zero disagreements; separate aperture tests below. 382 qualified optical references, 10 held; max time quadrature disagreement .00917. First archived exploratory script has 24-cap reference and max sampled (unweighted) tail; superseded by bounded-reference witness. No claim full reference convergence on all ellipsoids.

Aggregate qualified max-channel RMS, actual average optical ray events (not GPU work):
|Method|RMS|Ray events/pixel|
|---|---:|---:|
|Exact interval × center-shaded streak|.05100|13.78|
|Conditional midpoint4|.01305|60.42|
|Conditional midpoint8|.00435|124.62|
|Conditional random stratified4|.01643|63.64|
|Conditional ordinary Gauss4|.01431|65.54|
|Conditional ordinary Gauss8|.00635|141.07|
|Conditional sine warp4|.02409|83.54|
|Conditional sine warp8|.00808|168.06|
|Conditional sine warp16|.00287|341.39|
|Uniform whole shutter8|.06160|14.77|
|Uniform whole shutter32|.01959|59.75|

Sine warp hypothesis (t=mid+half sinθ to regularize tangent square root) LOSES at low work, likely because it emphasizes grazing optics and finite branches; ordinary midpoint is strongest simple result. Exact support avoids stochastic coverage errors, global32 mean abs coverage error .01413 and global8 .04334. Ordinary good streak textures and published appearance databases remain strong practical comparators; this center-sampled procedural streak is not a recreation of their precomputed images. Exact support does not imply exact radiance quadrature, near-TIR ellipsoids and hard occluder transitions may need high caps. Sampled optical tails log candidates separately, not silently certified.

## B. All internal exits of a water sphere without bounce loops

For an ideal homogeneous sphere and fixed incoming ray, all refracted/internal-reflected rays lie in incidence plane. Incidence angle and chord length remain constant, so internal Fresnel q before absorption is constant; outgoing direction z_j in that plane rotates by constant unit complex g from first exit z0. Use actual two geometric exits to derive g. For a distant angular radiance field represented by finite Fourier polynomial in this plane (e.g. restricted global spherical harmonics or authored degree-k polynomial), evaluate each weighted direction moment exactly:
M_m = F z_ref^m + W z0^m/(1-q_eff g^m),
where q_eff=F_internal exp(-σℓ), W=(1-F_entry)(1-F_internal) exp(-σℓ), ℓ chord length. Per-channel absorption allowed. At grazing limiting F=1 use reflection. For lossless sphere M_0=1. Orthogonal real basis vectors and complex conjugate preserve sign. Fourier coefficients of an authored degree k angular polynomial obtained with exact finite trigonometric equispaced DFT in ideal arithmetic, then contract M_m.

600 probes harmonic degree1/2/4/8/16, mixed incidence, including b→1 near tangency, max error1.42e-11 vs long explicit recurrence, no observed bound conflicts, no-loss energy error≤2.22e-16. Independent 288 cases actual geometric recurrence of sphere hit positions, independently repeated Snell/Fresnel, max5.94e-11, zero conflicts at1e-7 tolerance; max remaining path tail5e-12. First-only and 8 internal exit cap RMS roughly .022–.087 and .0041–.016 depending degree. Explicit reference averages ~105 actual geometric bounces on selected near-tangent-rich set; moment evaluator O(k) once coefficients available, not actual GPU speed. Numerical denominator near q→1 requires stable handling/outward validation; no arbitrary cap needed for valid ideal analytic domain.

Negative sharp-angular control: sample a hard angular bright patch, truncate Fourier degrees8/16, RMS .203/.0877 and worst .746/.296 across 288 channel queries. Thus ordinary sharp HDR sky textures or unknown local background do not qualify solely because of angular fit. Distant known environment must provide an actual certified angular approximation residual if studied; this witness only exact polynomial fields. Local geometry hit depends on exit position, not direction alone; ellipsoids do not preserve q/rotation, so refuse. No thin-film interference/polarization/chromatic dispersion claim. A cached angular coefficient representation is required for practical speed; computing a new DFT per ray can outweigh any savings.

## C. Exact vertical moving ellipse pixel×shutter coverage

Additional independent specialist: orthographic axis-aligned projected ellipse center (cx,cy+vt), radii rx,ry, pixel box [x0,x1]×[y0,y1]. At fixed x, half-height h(x)=ry sqrt(1-((x-cx)/rx)^2). Overlap length is positive-part differences of upper/lower edges with box bounds. Integrate each positive-part (a+vt)_+ over time analytically: [ (a+v t1)_+² - (a+v t0)_+² ]/(2v), static v=0 separate. After clipping, result piecewise quadratic in h. Split x at h thresholds from shutter endpoint/pixel-edge equalities. On each piece integrate a0+a1 h+a2 h² exactly: primitives in u=(x-cx)/rx are x, (rx ry/2)(u sqrt(1-u²)+asin u), rx ry²(u-u³/3). This computes exposure coverage even for very thin moving drops missed by MSAA. Horizontal motion may swap axes; arbitrary oblique/rotating ellipse or clipped unknown foreground does not qualify.

384 original coverage cases, 234 nonzero, minimum 3.87e-6 exposure. Samples compared against independent exact per-point quadratic shutter interval integrated over 256×256 spatial grid, differences ≤.000201, 128-grid convergence gap ≤.000739; one static boundary control rechecked at1024². High grid not exact mathematical reference; proof is calculus. Even 16×16 spatial samples missed 28 of 45 visible tiny streak cases in thin cohort. No fake energy at no hit. Slow inverse-CDF method selects x via exact cumulative area, t via clipped overlap length CDF and y uniform in current overlap. Fast method precomputes x pieces with cumulative masses, inverts with safeguarded Newton on monotonic primitive; time overlap is piecewise linear, solve quadratic inverse analytically, then y uniform. 2,056 deterministic sample controls, no outside geometry/time, fast vs slow max coordinate difference2.57e-10, average3.1–3.3 Newton iterations, max8. This samples the actual uniform hit volume, not heuristic elongated sprite, with exact total coverage measure.

48 independent small optical footprints with camera parallel, known authored far plane background and no foreground occlusion, smooth and discontinuous patterns. Full per-sample ellipsoid Fresnel/Beer/internal reflection, 64 bounce cap; independent 256 vs384 conditioned sample references differed max .00129 and sampled tail max6.5e-5, all qualified at .003. Compare signed droplet contrast (drop minus the known background at same point, times coverage), not entire rendered pixel. Positive geometry sampling uses shifted low-discrepancy or random points; equal sample count does not guarantee QMC monotonic error.
|Method|Smooth RMS / mean ray events|Sharp RMS / mean ray events|
|---|---:|---:|
|Conditioned QMC4|.00401 /62|.00268 /64|
|Conditioned QMC8|.00477 /123|.00392 /120|
|Conditioned QMC16|.00190 /244|.00208 /235|
|Conditioned random8|.00410 /135|.00476 /129|
|Global64|.00888 /73|.01083 /72|
|Spatial16×16 plus exact temporal midpoint|.00860 /243|.00647 /320|

Global64 misses 32/48 droplets; conditioned16 misses none. Global8 may be cheaper and occasionally comparable where overall contrast tiny. Grid reference is a strong exact-at-point coverage comparator, not fake conventional sprite. Shutter-area geometry and conditional sample density are exact in ideal arithmetic; radiance variation remains sampled and unbounded generally. Inverse CDF setup, transcendental operations, robust finite precision, GPU scheduling, and spatial/tangent pose variations remain to profile. Unknown occlusion or geometry must refuse; opaque depth in section A is exact per ray only, not aperture proof.

## Recommendation
Research GO as three independent optional components: exact rare streak-support interval, all-order sphere optics only with known finite angular field, exact subpixel vertical streak exposure/conditioned sampling only with its declared geometry/visibility. HOLD native default. No GPU or actual picture claims; subpixel visual proxy metrics are synthetic. All scripts plain Node20+ deterministic Float64. Exact logs in results.json, separate sharp angular negative. Source committed before heavy work, no lost data needed.
