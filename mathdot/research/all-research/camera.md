# Camera, blur, exposure and color

34 studies. Back to [all research](../ALL_RESEARCH.md), which explains the words used here.

## For any engine

### On a branch (3)

<a id="c-final-picture"></a>
**Final picture: metering, local exposure, glow, tone curve.** One optional chain for metering, local exposure (bilateral grid), glow and tone curve, set per level. Takes back most of the hue shift that per-channel tone curves cause.  
*From its notes:* Everything that happens between the lit scene and the screen, as one optional chain. … It is set per level, in the group Mathdot Look of an Environment, or for the whole project with rendering/mathdot/final_picture/look. … The darkest 10 % and the brightest 12.5 % are left out. … Three separate channels push orange to yellow and blue to cyan, so 60 % of the hue is taken back from the scene, in Oklab.  
*Where:* [`mathdot/checks/final-picture`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/checks/final-picture), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="c-motion-blur"></a>
**Motion blur.** Motion blur from the engine's motion vectors with a tile maximum, so moving things streak over their edges. Compared with 64 added-up pictures.  
*From its notes:* Film shows a sword stroke as a streak, because light falls on it for a moment. … A game without blur shows it as a row of frozen swords. … It's off by default: Project Settings Rendering Mathdot Motion Blur Enabled. … Camera Motion: how much of the camera's own motion is blurred.  
*Where:* [`mathdot/checks/motion-blur`](https://github.com/kasherdata/Mathdot/tree/8f9ada9bba1827a26e9f457efcd7005f7b539c0a/mathdot/checks/motion-blur), branch `review/claude-cloud-motion-blur`, commit 8f9ada9bba, 2026-12-30

<a id="motion-blur"></a>
**Motion blur: how it works.** Cloud Claude: motion blur from each pixel's own movement, scaled to the shutter time so that it looks alike at any frame rate, camera part adjustable.  
*From its notes:* Where nothing moved by itself, it follows from the distance and the camera. … The way is scaled to the time the shutter is open, which is the same at any frame rate, and the camera's part can be turned down. … For each tile, as wide as the longest blur, the shader keeps the longest way in it, and then the longest that can reach it from a neighbor. … Tiles where nothing moves are only copied.  
*Related:* [dissipative-visual-oscillator](animation.md#dissipative-visual-oscillator)  
*Where:* [`mathdot/research/motion-blur`](https://github.com/kasherdata/Mathdot/tree/8f9ada9bba1827a26e9f457efcd7005f7b539c0a/mathdot/research/motion-blur), branch `review/claude-cloud-motion-blur`, commit 8f9ada9bba, 2026-12-30

### Works on paper (21)

<a id="anthropic-grh-dof-zero-tail"></a>
**GRH proof-body transfer: circular DoF zero-tail sampler pruning.** Skip depth of field samples that provably add nothing. Same picture; gain depends on the scene.  
*From its notes:* Most promising specialist: compute circular DoF with near blur disabled, finite valid input; no additional texture/metadata needed. … Preserve original recurrence arithmetic first. … Once shader's actual F32 lower smoothstep edge radius−.5 = 2a, every remaining tap has zero weight (radius increases). … Candidate uses 4,430,682 texture samples (53.832% fewer per pixel nominal); full-workgroup-max model 5,115,136 (46.700% fewer).  
*Related:* [glow-dark-tile-certificate](speed.md#glow-dark-tile-certificate)  
*Where:* [`mathdot/research/anthropic-grh-dof-zero-tail`](https://github.com/kasherdata/Mathdot/tree/d34ae8edefcb72c8142b686848111974077cba08/mathdot/research/anthropic-grh-dof-zero-tail), branch `review/anthropic-grh-dof-zero-tail`, commit d34ae8edef, 2026-12-29

<a id="aperture-covariance-layered-bokeh"></a>
**Aperture-space covariance bounds for layered square bokeh.** Blur of two layers in depth of field isn't independent; keep their overlap across the lens. For square cinematic lenses.  
*From its notes:* L32–66 CoC mapping (prior physical focal work untouched); … Adaptive split largest weighted error cell into four; return accepted only when worst channel bound ≤ chosen ε. … Three moment images, conceptual RGBA32F each if RGB packed/padded =48 bytes/pixel (~95 MiB 1080p, ~380 MiB 4K), plus input layer render targets, scratch, SAT construction, precision bounds, hidden-geometry draw cost and resource lifetime; restricted regions/local tile prefix can reduce.  
*Sources:* [doi 10.1111/j.1467-8659.2012.02097.x](https://doi.org/10.1111/j.1467-8659.2012.02097.x), [realtimerendering.com/advances/s2018/index.htm](https://www.realtimerendering.com/advances/s2018/index.htm), [gpuopen.com/manuals/fidelityfx_sdk/techniques/depth-of-field](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/depth-of-field/), [selgrad.org/publications/2018_i3d_FHSS.pdf](https://selgrad.org/publications/2018_i3d_FHSS.pdf)  
*Where:* [`mathdot/research/aperture-covariance-layered-bokeh`](https://github.com/kasherdata/Mathdot/tree/5cee293ac634cde1f333b03904ed0c25f79d2268/mathdot/research/aperture-covariance-layered-bokeh), branch `review/aperture-covariance-layered-bokeh`, commit 5cee293ac6, 2026-12-29

<a id="authored-emission-protected-bloom"></a>
**Authored emission protection under HDR glow downsampling.** Keep small bright lamps from flickering or vanishing in glow by carrying their exact covered area. Needs author data.  
*From its notes:* HOLD engine integration; optional author-controlled optical bloom for known visible emission only. … Native retained 0–37.24% of true source glow flux; σ .25/energy120 case 2.613% and 76.52% temporal total-flux coefficient of variation, despite source-integrated flux constant. … 1% loss certificate admits all width .01/.05, 5,691 at width .2, 2,567 at width1.0, admitted max actual relative loss .97%; unconditional width1 actual maximum 39.43%.  
*Sources:* [docs.godotengine.org/en/stable/tutorials/3d/environment_and_](https://docs.godotengine.org/en/stable/tutorials/3d/environment_and_post_processing.html), [docs.godotengine.org/en/4.8/classes/class_environment.html](https://docs.godotengine.org/en/4.8/classes/class_environment.html), [graphicrants.blogspot.com/2013/12/tone-mapping.html](https://graphicrants.blogspot.com/2013/12/tone-mapping.html), [realtimerendering.com/advances/s2014/index.html](https://www.realtimerendering.com/advances/s2014/index.html) and 1 more in the notes  
*Where:* [`mathdot/research/authored-emission-protected-bloom`](https://github.com/kasherdata/Mathdot/tree/9e7d26f68552dcf70fa8edeb9a7c38c17b4caab7/mathdot/research/authored-emission-protected-bloom), branch `review/authored-emission-protected-bloom`, commit 9e7d26f685, 2026-12-29

<a id="cinematic-4d-aperture-detail"></a>
**Cinematic depth of field: true hidden layers and focused detail.** Depth of field needs what lies hidden behind the front layer; store partial hidden layers instead of adding clever rays.  
*From its notes:* Recommendation: quality-first conventional full/partial hidden-depth layers, smooth aperture convolution and carefully resolved sharp subject; … 128 marginal RMS improvement ~5.7% vs layer4 alone but temporal residual worsens ~11.2%. … At 4× source grid and guard padding, (256+50)×(192+50)×16×3 = 3,554,496 actual plane evaluation sites (72.32 per output pixel) before 8 separate premultiplied channel FFT convolutions for near/far; focus no blur.  
*Sources:* [selgrad.org/publications/2018_i3d_FHSS.pdf](https://selgrad.org/publications/2018_i3d_FHSS.pdf), [gpuopen.com/manuals/fidelityfx_sdk/techniques/depth-of-field](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/depth-of-field/), [graphics.cs.utah.edu/research/projects/area-restir/](https://graphics.cs.utah.edu/research/projects/area-restir/)  
*Where:* [`mathdot/research/cinematic-4d-aperture-detail`](https://github.com/kasherdata/Mathdot/tree/c33edfb31d493afdccd0e543fb35fee1fca88464/mathdot/research/cinematic-4d-aperture-detail), branch `review/cinematic-4d-aperture-detail`, commit c33edfb31d, 2026-12-30

<a id="circular-bokeh-moment-cubature"></a>
**Circular depth-of-field: moment-balanced disk cubature (HOLD).** Lens sample points with balanced moments: more even blur disks at the same count.  
*From its notes:* No renderer, default, engine configuration, or game changes. … CPU float64 mathematical witness, not a native shader/GPU benchmark. … The candidate is not a general postprocess replacement. … These are interior pixels, constant abs CoC≥4 so composite RGB mix=1; no border, exact shader FP32/FP16, odd dimension, raster differences, or TAA claims.  
*Sources:* [doi 10.1080/10867651.1997.10487479](https://doi.org/10.1080/10867651.1997.10487479), [graphics.pixar.com/library/DistributedRayTracing/paper.pdf](https://graphics.pixar.com/library/DistributedRayTracing/paper.pdf), [developer.nvidia.com/gpugems/gpugems3/part-iv-image-effects/](https://developer.nvidia.com/gpugems/gpugems3/part-iv-image-effects/chapter-28-practical-post-process-depth-field)  
*Where:* [`mathdot/research/circular-bokeh-moment-cubature`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/circular-bokeh-moment-cubature), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="frontier-fourier-shutter"></a>
**Guarded Fourier shutter sampling for authored periodic materials.** Motion blur of periodic patterns from their waves instead of many samples.  
*From its notes:* Inspiration Alpöge–Claude Lean Fourier translation/inversion lemmas; independent classical Fourier translation phase and midpoint quadrature, not proof-specific results. … Root reran node run.cjs: 1000 synthetic 8-mode scenes, 762 accepted, zero observed violations 1e-7, max accepted error .00099982. … Fast-linear 200/200 accepted mean error6.945e-6 at15.99 nominal trig vs midpoint8 mean .02756 at64 trig with175 failures, midpoint16 137 failures.  
*Sources:* [github.com/lsernau/grh-lean/blob/main/grh/src/Lib/General/An](https://github.com/lsernau/grh-lean/blob/main/grh/src/Lib/General/Analysis/FourierTransforms.lean)  
*Where:* [`mathdot/research/frontier-fourier-shutter`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/frontier-fourier-shutter), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="frontier-hdr-exposure-consensus"></a>
**Registered-reference exposure consensus (CPU HDR temporal experiment).** Steadier exposure by agreeing over several points in time. Needs a known reference.  
*From its notes:* Define synthetic log luminance as scene base b_i + global nuisance exposure g(t), plus localized effects and/or composition changes. … Also compare tile consensus with fixed EMA, spread-adaptive gain and innovation-adaptive gain. … These last adaptive choices failed to beat trained fixed alpha=1 on stable-reference scope. … 7 families ×20 training shots ×96 frames =13,440 training frames; independent seed, 7×40×96 =26,880 held-out frames, 8 luminance probes per frame.  
*Sources:* [research-information.bris.ac.uk/en/publications/photographic](https://research-information.bris.ac.uk/en/publications/photographic-tone-reproduction-for-digital-images/), [cgl.ethz.ch/publications/papers/paperAyd14b.php](https://cgl.ethz.ch/publications/papers/paperAyd14b.php)  
*Where:* [`mathdot/research/frontier-hdr-exposure-consensus`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/frontier-hdr-exposure-consensus), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="frontier-shutter-coverage"></a>
**Analytic shutter coverage for moving strips (CPU research).** Exact coverage of a moving thin strip over the shutter time: 85 to 93 % less error than one middle sample.  
*From its notes:* A screen-space opaque 1D strip with known ordered boundaries covers one unit pixel by clamp(right,0,1)-clamp(left,0,1). … Integrate a linear boundary over shutter time exactly from two endpoints. … Split each quadratic at real roots of x=0 and x=1, integrate the clipped polynomial over each interval. … Gauss8 .00134698/.00223851; two-endpoint chord2 .04933175/.00988245; hybrid .00017845/.00011994 (84.6% / 93.0% lower than midpoint).  
*Sources:* [doi 10.1145/2010324.1964949](https://doi.org/10.1145/2010324.1964949), [doi 10.1111/cgf.12985](https://doi.org/10.1111/cgf.12985), [radiantflux.net/papers/tvcg17/](https://radiantflux.net/papers/tvcg17/)  
*Related:* [proof-guarded-spacetime-spectral](textures.md#proof-guarded-spacetime-spectral), [proof-linear-shutter-harmonics](#proof-linear-shutter-harmonics)  
*Where:* [`mathdot/research/frontier-shutter-coverage`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/frontier-shutter-coverage), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="google-math-corpus-inventory-radial-diffraction-profile"></a>
**Guarded radial diffraction pupil profile (Zernike–Bessel transfer).** Glare rings of a round lens with small errors, from a short series.  
*From its notes:* Not a replacement for geometric depth-of-field, not a game camera simulation. … WavefrontSWRF.lean:653 exact radial Zernike Fourier identity, :182 normalization counterexample, :707 original printed Fourier formula counterexample. … Correct radial exponent sign and area normalization matter. … Near Airy zeros absolute error bound permits large relative error; physical energy and finite pixel integration need separate checks.  
*Sources:* [arXiv 2506.16847](https://arxiv.org/abs/2506.16847), [arXiv 2607.28860](https://arxiv.org/abs/2607.28860), [arXiv 2608.29086](https://arxiv.org/abs/2608.29086), [github.com/google-deepmind/formal-papers-2025/blob/2b76adaae](https://github.com/google-deepmind/formal-papers-2025/blob/2b76adaaed316373e74e4d8467083fc1f8d8b6c7/arxiv/2506.16847/Papers/arxiv_2506_16847/WavefrontSWRF.lean#L653)  
*Where:* [`mathdot/research/google-math-corpus-inventory/radial-diffraction-profile`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/google-math-corpus-inventory/radial-diffraction-profile), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="lens-aperture-correlated-visibility"></a>
**Correlated finite-aperture lens visibility, disk/iris moments and targeted bokeh shading.** Depth blur where near and far edges hide each other at the same lens point; targeted extra samples only there. Not for general live use.  
*From its notes:* Deterministic CPU F64 synthetic camera, no GPU, no engine changes or default edits. … At the intersection, affine edge function … At h=1−2^-32, general edge-sector subtraction has ~1.9% relative area error (cap~6.7e−15), eventually loses cap entirely at ~1.3e−17. … Layered source textures must preserve actual disocclusion/visibility and material; storing multiple depth/color layers costs bandwidth (per layer full 4K R32 depth ~33.2MB, RGBA16F color ~66.4MB before IDs etc).  
*Sources:* [research.nvidia.com/publication/2024-07_area-restir-resampli](https://research.nvidia.com/publication/2024-07_area-restir-resampling-real-time-defocus-and-antialiasing), [research.nvidia.com/labs/rtr/publication/liu2025splatting/](https://research.nvidia.com/labs/rtr/publication/liu2025splatting/), [developer.nvidia.com/gpugems/gpugems3/part-iv-image-effects/](https://developer.nvidia.com/gpugems/gpugems3/part-iv-image-effects/chapter-28-practical-post-process-depth-field), [developer.nvidia.com/gpugems/gpugems/part-iv-image-processin](https://developer.nvidia.com/gpugems/gpugems/part-iv-image-processing/chapter-23-depth-field-survey-techniques) and 2 more in the notes  
*Where:* [`mathdot/research/lens-aperture-correlated-visibility`](https://github.com/kasherdata/Mathdot/tree/78b7fda488f1bdf806a822b5ce80274ee2d02229/mathdot/research/lens-aperture-correlated-visibility), branch `review/lens-aperture-correlated-visibility`, commit 78b7fda488, 2026-12-29

<a id="perceptual-gamut-bernstein"></a>
**Optional perceptual gamut compression: exact hue-ray boundary and Bernstein prefix certificate.** Bring too strong colors back into range along lines of equal hue, with a proven border.  
*From its notes:* Four source-modeled SDR AgX settings and randomized inputs; no perceptual observer study, GPU timing, ACES2 equivalence, or actual frame comparison. … Tonemap shader, AgX and final SDR conversion: AgX intentionally leaves signed outset RGB (comments say negative components may assist later grading), and color correction clamps before lookup (lines 911–944). … Use F64 reference, 12 steps, and refuse when finite interval error not bounded. … Zero observed Bernstein false admissions.  
*Sources:* [docs.acescentral.com/system-components/output-transforms/tec](https://docs.acescentral.com/system-components/output-transforms/technical-details/rendering-overview/), [docs.acescentral.com/system-components/output-transforms/tec](https://docs.acescentral.com/system-components/output-transforms/technical-details/gamut-compression/), [github.com/KhronosGroup/ToneMapping/blob/main/PBR_Neutral/RE](https://github.com/KhronosGroup/ToneMapping/blob/main/PBR_Neutral/README.md), [allenwp.com/blog/2025/05/29/allenwp-tonemapping-curve/](https://allenwp.com/blog/2025/05/29/allenwp-tonemapping-curve/) and 2 more in the notes  
*Where:* [`mathdot/research/perceptual-gamut-bernstein`](https://github.com/kasherdata/Mathdot/tree/df3f3d659f9c4b3d574a3136d9da54b9263b89e5/mathdot/research/perceptual-gamut-bernstein), branch `review/grumbus-perceptual-gamut-bernstein`, commit df3f3d659f, 2026-12-29

<a id="portrait-hair-dof-reference"></a>
**Known-layer portrait/hair depth-of-field reference.** Reference pictures of a head with fine hair and depth blur, to judge real-time methods.  
*From its notes:* CPU reference only, not Godot native output. … Original neutral clothed mannequin with simple analytically shaped head, eyelids, eye features, and true curve hair cap/1,100 combed strands +190 side flyaways +28 temple strands. … Actual pinhole and finite-aperture images, each 640×480 at 1:1 … 640×480, nominal eye-focus head height ~195px.  
*Where:* [`mathdot/research/portrait-hair-dof-reference`](https://github.com/kasherdata/Mathdot/tree/e74aa89a7464fd3b6008120d1b507bd7a9cb6d2f/mathdot/research/portrait-hair-dof-reference), branch `review/portrait-hair-dof-reference`, commit e74aa89a74, 2026-12-30

<a id="proof-cut-psf-tail"></a>
**Bounded positive power-law blur tails (HOLD).** Wide soft glare tail as positive blurs with a limit on what is cut off.  
*From its notes:* Lines 49–73 (lintegral_formalDegree_mul_decay_le) and 94–125 (formalDegree_mul_volume_ball_le) bound integrated decay and ball volume respectively. … Local tap counts versus safe global: localized 2,470,400→867,024 (64.9% less); far-ring 2,470,400→1,183,004 (52.1% less); smooth 2,230,400→1,911,116 (14.3% less); randomHDR equal (no benefit); constant and lowcontrast already use radius1 globally. … Fixed radius8 fails 2,549 queries, max error up to 3.94.  
*Sources:* [raw.githubusercontent.com/lsernau/grh-lean/72fead102f663d5c7](https://raw.githubusercontent.com/lsernau/grh-lean/72fead102f663d5c7a407964a13dc0cf9d977207/grh/src/New/Spanning/Bessel/CutTailBound.lean), [scixplorer.org/abs/1969A%26A.....3..455M/abstract](https://scixplorer.org/abs/1969A%26A.....3..455M/abstract), [ned.ipac.caltech.edu/level5/Stetson/Stetson2_2_1.html](https://ned.ipac.caltech.edu/level5/Stetson/Stetson2_2_1.html)  
*Where:* [`mathdot/research/proof-cut-psf-tail`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/proof-cut-psf-tail), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="proof-guarded-chirp-shutter"></a>
**Authored quadratic-phase shutter integration (077/079/080 public math intake).** Motion blur of a pattern that speeds up, by formula.  
*From its notes:* Actual p.1 Theorem1.1: compact smooth positively curved 2D surface in R³, definite second fundamental form, smooth boundary allowed, diagonal L^p extension bound for 3p∞ with surface- and p-dependent constant. … It is not a pointwise or temporal reconstruction guarantee for a moving textured polygon. … Almost everywhere continuum limit does not bound fixed discrete temporal error. … Candidate worst absolute error 4.87e−5; chosen branch counts and controls in results.json.  
*Sources:* [github.com/openai/math/blob/main/preprints/Diagonal-Fourier-](https://github.com/openai/math/blob/main/preprints/Diagonal-Fourier-extension-for-positively-curved-surfaces-in-three-dimensions-September-24-2026/Diagonal-Fourier-extension-for-positively-curved-surfaces-in-three-dimensions-September-24-2026.pdf), [github.com/openai/math/blob/main/preprints/Critical-local-sm](https://github.com/openai/math/blob/main/preprints/Critical-local-smoothing-for-the-three-dimensional-wave-equation-September-24-2026/paper.pdf), [github.com/openai/math/blob/main/preprints/Endpoint-converge](https://github.com/openai/math/blob/main/preprints/Endpoint-convergence-for-the-planar-Schrodinger-equation-September-24-2026/paper.pdf)  
*Where:* [`mathdot/research/proof-guarded-chirp-shutter`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/proof-guarded-chirp-shutter), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="proof-linear-shutter-harmonics"></a>
**Analytic shutter average of authored finite harmonic radiance (HOLD).** Average of repeating light over the shutter time by formula.  
*From its notes:* Bounds on position and frequency are combined in a specialized Bessel/automorphic construction. … FillingData.lean lines 10–21 and 30–34 assemble this structure to control Fourier decay of translated integrals. … Guarded analytic result zero observed violations, max error 3.613e-7 due to permitted midpoint. … Adaptive GL8 zero observed violations, max error ≤6.67e-16; always more accurate in these synthetic smooth tracks, but computes more.  
*Sources:* [raw.githubusercontent.com/lsernau/grh-lean/72fead102f663d5c7](https://raw.githubusercontent.com/lsernau/grh-lean/72fead102f663d5c7a407964a13dc0cf9d977207/grh/src/New/Spanning/Frames/RealBandLimits.lean), [raw.githubusercontent.com/lsernau/grh-lean/72fead102f663d5c7](https://raw.githubusercontent.com/lsernau/grh-lean/72fead102f663d5c7a407964a13dc0cf9d977207/grh/src/New/Spanning/Bessel/FillingData.lean)  
*Related:* [proof-guarded-spacetime-spectral](textures.md#proof-guarded-spacetime-spectral), [shutter-visibility-polynomials](#shutter-visibility-polynomials), [frontier-shutter-coverage](#frontier-shutter-coverage)  
*Where:* [`mathdot/research/proof-linear-shutter-harmonics`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/proof-linear-shutter-harmonics), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="proof-tetrahedral-lut-two-line"></a>
**Two-line tetrahedral 3D color-LUT sampling (explicit authored quality mode, review only).** Color tables read by tetrahedra from two line reads: smoother grays with fewer table entries.  
*From its notes:* 3D is one textureLod(source_color_correction,color,0.0).rgb; … 25,200 arbitrary randomized LUT queries across nine dimension sets (1×1×1, degeneracy/noncube, 2³, non-power-of-two,17³,33³) and four formats: F32, modeled half, UNORM8, modeled SRGB8 decode per texel before filtering. … Model nearest phase quantization Q=16,256 (4/8 fractional bits) and F32 normalized coordinate rounding: max arbitrary high-contrast random LUT output error .0296331 / .00182680.  
*Sources:* [journal.smpte.org/conferences/SMPTE%202018/13/](https://journal.smpte.org/conferences/SMPTE%202018/13/), [journal.smpte.org/periodicals/SMPTE%20Motion%20Imaging%20Jou](https://journal.smpte.org/periodicals/SMPTE%20Motion%20Imaging%20Journal/129/2/17/), [developer.nvidia.com/gpugems/gpugems2/part-iii-high-quality-](https://developer.nvidia.com/gpugems/gpugems2/part-iii-high-quality-rendering/chapter-20-fast-third-order-texture-filtering), [developer.nvidia.com/gpugems/gpugems2/part-iii-high-quality-](https://developer.nvidia.com/gpugems/gpugems2/part-iii-high-quality-rendering/chapter-24-using-lookup-tables-accelerate-color) and 1 more in the notes  
*Related:* [authored-hue-sector-lut](#authored-hue-sector-lut)  
*Where:* [`mathdot/research/proof-tetrahedral-lut-two-line`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/proof-tetrahedral-lut-two-line), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="sharp-subject-dof-real-edge-band"></a>
**Sharp-subject DoF: capture only the real hidden background needed by the blur.** Sharp person, blurred background: draw the hidden background only in the band the blur needs (about 42 % of it).  
*From its notes:* Independent finite-aperture proof and CPU synthetic witness, not native Godot rendering, GPU timing, or real person/photo. … Frame0/nearby frame1: 33,972/34,060 actual hidden source samples needed (41.92%/42.03% of all hidden source); … Cutout grille 36,745 (43.84% hidden),17.89% output film extra. … Unknown support max84.92/85.64% on visible edge samples, even though mean 5.62/5.63%.  
*Sources:* [selgrad.org/publications/2018_i3d_FHSS.pdf](https://selgrad.org/publications/2018_i3d_FHSS.pdf), [gpuopen.com/manuals/fidelityfx_sdk/techniques/depth-of-field](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/depth-of-field/)  
*Where:* [`mathdot/research/sharp-subject-dof-real-edge-band`](https://github.com/kasherdata/Mathdot/tree/a03c339b641ae1a69d159f1afdd5a1e1fe7f8e0d/mathdot/research/sharp-subject-dof-real-edge-band), branch `review/sharp-subject-dof-real-edge-band`, commit a03c339b64, 2026-12-30

<a id="shutter-visibility-polynomials"></a>
**Shutter-time visibility with lazy rational depth and positive radiance moments.** Which surface is in front at each moment of the shutter time, exactly, with colors that change.  
*From its notes:* Gribel et al., Analytical Motion Blur Rasterization with Compression (time-dependent edge equations, rational attributes and visibility compression already known); … If winner maximum other minimum, no degree-5 pair needed. … For a known twice-differentiable coordinate path second-derivative bound M, chord error ≤M h²/8 (rigid orbit radius r and angular speed ω gives rω² h²/8); need propagate this to edge/depth interval bounds and subdivide, or separate higher-order Bézier motion.  
*Sources:* [docs.godotengine.org/en/4.4/tutorials/animation/creating_mov](https://docs.godotengine.org/en/4.4/tutorials/animation/creating_movies.html), [docs.godotengine.org/en/stable/tutorials/rendering/composito](https://docs.godotengine.org/en/stable/tutorials/rendering/compositor.html), [fileadmin.cs.lth.se/graphics/research/papers/2007/stochrast/](https://fileadmin.cs.lth.se/graphics/research/papers/2007/stochrast/), [fileadmin.cs.lth.se/graphics/research/papers/2010/mbraster/m](https://fileadmin.cs.lth.se/graphics/research/papers/2010/mbraster/mb_render.pdf) and 4 more in the notes  
*Related:* [proof-linear-shutter-harmonics](#proof-linear-shutter-harmonics)  
*Where:* [`mathdot/research/shutter-visibility-polynomials`](https://github.com/kasherdata/Mathdot/tree/39ddb67f3e1741e3056359fc91436520fec35d2a/mathdot/research/shutter-visibility-polynomials), branch `review/shutter-visibility-polynomials`, commit 39ddb67f3e, 2026-12-29

<a id="shutter-visibility-run-integration"></a>
**Exact shutter visibility runs for depth-layered motion blur.** Motion blur by depth layers with exact times for each covered stretch.  
*From its notes:* Current source RD effects inventory contains motion-vector store and TAA but no built-in motion-blur effect file in that directory. … Treat invalid sentinel, nonfinite, camera cut, viewport/resolution changes explicitly, not a legitimate large vector. … Same previous/current endpoints but additional displacement 16t(t+1) within exposure (zero at t=-1,0) changes .03 on1481/1536 pixels, max2.94; linear 256-sample error vs exact linear reference ≤.001575, much smaller.  
*Sources:* [casual-effects.com/research/McGuire2012Blur/McGuire12Blur.pd](https://casual-effects.com/research/McGuire2012Blur/McGuire12Blur.pdf), [diglib.eg.org/items/b44c10f7-f377-4ec6-b396-588d4c831bdf](https://diglib.eg.org/items/b44c10f7-f377-4ec6-b396-588d4c831bdf)  
*Where:* [`mathdot/research/shutter-visibility-run-integration`](https://github.com/kasherdata/Mathdot/tree/15c5ffdb1a689cf8caca40cdab5052098d97d0f0/mathdot/research/shutter-visibility-run-integration), branch `review/shutter-visibility-run-integration`, commit 15c5ffdb1a, 2026-12-29

<a id="virtual-clipped-anamorphic-pupil"></a>
**Authored virtual oval and clipped off-axis bokeh.** Oval and cat-eye blur spots as in cinema lenses, as an artistic choice.  
*From its notes:* Decision: useful optional cinematic look when the author wants anamorphic-style oval and off-axis cat-eye highlights, not a universal improvement to all cameras. … This is an authored geometric effective pupil, not a real calibrated lens, physical construction, aberration or screen-space hidden pixel reconstruction. … Transform u in D to A=(.32 ux,.68 uy), hence pupil ellipse and offset elliptical stop; radius of circular equal-area control sqrt(.32×.68).  
*Sources:* [www-graphics.stanford.edu/papers/camera/gamma-corrected/](https://www-graphics.stanford.edu/papers/camera/gamma-corrected/), [pbr-book.org/3ed-2018/Camera_Models/Realistic_Cameras](https://pbr-book.org/3ed-2018/Camera_Models/Realistic_Cameras)  
*Where:* [`mathdot/research/virtual-clipped-anamorphic-pupil`](https://github.com/kasherdata/Mathdot/tree/e61504306b7832969e296fb10f87e8089ce48a09/mathdot/research/virtual-clipped-anamorphic-pupil), branch `review/virtual-clipped-anamorphic-pupil`, commit e61504306b, 2026-12-30

<a id="virtual-tilt-swing-focus"></a>
**Virtual tilt/swing focal plane: optional cinematic camera research.** Tilted focus plane as an artistic camera setting.  
*From its notes:* Decision: authored camera quality candidate, not new mathematics or a universal DoF correction. … In real optical models a movable lens changes the plane that comes into focus. … Independent ideal virtual paraxial geometry: camera origin O in lens plane with unit normal n, sensor point S=-v q, q=(u,w,1), positive f and v. … 18,923,520 actual camera aperture rays (3×128²×385), zero invalid focus pixels.  
*Sources:* [arXiv 1102.0048](https://arxiv.org/abs/1102.0048)  
*Where:* [`mathdot/research/virtual-tilt-swing-focus`](https://github.com/kasherdata/Mathdot/tree/dd0314e94ee929487c239a55a5f2b8cb5a197c93/mathdot/research/virtual-tilt-swing-focus), branch `review/virtual-tilt-swing-focus`, commit dd0314e94e, 2026-12-30

### Right but tiny (1)

<a id="authored-hue-sector-lut"></a>
**Authored hue-sector color LUT specialist (HOLD).** Color tables are exact within hue sectors with fewer reads. Specialist, no gain over one hardware read.  
*From its notes:* Actual Mathdot tonemap.glsl lines456–465 uses 1D per-channel correction or a single hardware 3D texture sample. … In a LUT cell, if the three integer lower cell indices differ, channel order is fixed throughout the interior; the function is affine there. … Order and grid-aligned knot families maximum guarded errors 7.394e−6 and7.108e−6 versus trilinear33 .001856/.002083; modeled RGB16 storage 4,374 vs215,622 bytes (49.3× smaller; excludes actual GPU padding and format overhead).  
*Sources:* [journal.smpte.org/periodicals/SMPTE%20Motion%20Imaging%20Jou](https://journal.smpte.org/periodicals/SMPTE%20Motion%20Imaging%20Journal/129/2/17/), [docs.acescentral.com/clf/specification/](https://docs.acescentral.com/clf/specification/)  
*Related:* [proof-tetrahedral-lut-two-line](#proof-tetrahedral-lut-two-line)  
*Where:* [`mathdot/research/authored-hue-sector-lut`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/authored-hue-sector-lut), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

### Record (1)

<a id="cutscene-dof-ordinary-gate"></a>
**Cutscene depth of field — ordinary-first gate, HOLD new renderer work.** For cutscenes, ordinary depth of field with the right lens values is good enough against a path tracer.  
*From its notes:* Actual scene images via Rig lane's Blender Cycles offline CPU renderer; … Godot 4.8 baseline is exact source-shaped CPU simulation, not an actual native Forward+ frame. … At strong actual aperture, manually annotated face ROI gradient energy relative actual pinhole: matched all-depth high circle 95.26%; practical far-only physical high circle99.71%; true reference ~99.41% (reference noise and physical blur); true bg+preserved100% by construction.  
*Related:* [c/look-test](tools.md#c-look-test)  
*Where:* [`mathdot/research/cutscene-dof-ordinary-gate`](https://github.com/kasherdata/Mathdot/tree/7be79a4bcf4995203e13d64a5a576eb0afda2ae2/mathdot/research/cutscene-dof-ordinary-gate), branch `review/cutscene-dof-ordinary-gate`, commit 7be79a4bcf, 2026-12-30

### Failed (2)

<a id="gln-positive-aperture-psf-atoms"></a>
**Rectangular aperture diffraction: positive spectral separability screen.** Glare of a rectangular lens by color as a few products: doesn't fit well enough.  
*From its notes:* Strong conventional Gaussian quadrature wins the attempted fit; fixed-kernel signed SVD is stronger still. … Two aperture aspect ratios (4×4 and 2×8 diffraction widths at 550 nm), 65² pixel-integrated kernel fit, 81 wavelengths 380–780nm by 5nm. … Two-line narrow controls: Gauss rank6 about 2.27e−10 / 1.76e−9 L1, proposed atom fit 1.72% / 1.98% on fixed midpoint8 model. … Gauss midpoint64 versus midpoint256 0.711% square, .348% slit; spectral two-line Gauss below quadrature error.  
*Sources:* [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/ForMathlib/Analysis/SumBounds.lean#L56-L77), [resources.mpi-inf.mpg.de/lensflareRendering/pdf/flare.pdf](https://resources.mpi-inf.mpg.de/lensflareRendering/pdf/flare.pdf), [froyok.fr/blog/2021-12-ue4-custom-bloom/resources/papers/tem](https://www.froyok.fr/blog/2021-12-ue4-custom-bloom/resources/papers/temporal_glare_realtime_dynamic_simulation.pdf)  
*Where:* [`mathdot/research/gln-positive-aperture-psf-atoms`](https://github.com/kasherdata/Mathdot/tree/f1a9ca86da35a7bc226d6b3accd70785205422cd/mathdot/research/gln-positive-aperture-psf-atoms), branch `review/gln-positive-aperture-psf-atoms`, commit f1a9ca86da, 2026-12-30

<a id="phase-stable-post-sharpen"></a>
**Phase-stable post-upscale sharpening — HOLD generic deployment.** Sharpening that adapts to motion: not worth the extra work.  
*From its notes:* Original synthetic images and CPU tests only. … Score RGB RMS, temporal error-change RMS, worst 1% pixel-time RMS. … Strict cap1.5 admits only0.13% of Lanczos2 pixels and23.58% cubic2, cap2 admits89.36% at2 and92.84% at1.5. … Cap2 per-axis L1 allows up to 4x noise gain in two-pass worst case; sharpener can create new extrema; post-clamp breaks mathematical identity.  
*Sources:* [gpuopen.com/manuals/fidelityfx_sdk/techniques/contrast-adapt](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/contrast-adaptive-sharpening/), [gpuopen.com/manuals/fidelityfx_sdk/techniques/super-resoluti](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/super-resolution-temporal/), [docs.godotengine.org/en/4.8/tutorials/3d/resolution_scaling.](https://docs.godotengine.org/en/4.8/tutorials/3d/resolution_scaling.html)  
*Where:* [`mathdot/research/phase-stable-post-sharpen`](https://github.com/kasherdata/Mathdot/tree/e6df61b68348e37871d314b2a47a8fb0f614688a/mathdot/research/phase-stable-post-sharpen), branch `review/phase-stable-post-sharpen`, commit e6df61b683, 2026-12-30

## Only for Godot

### Built (1)

<a id="color-lut-endpoint-coordinates"></a>
**Endpoint-correct color-grading LUT coordinates (research-only).** Color tables are read half a texel off at the ends, so black and white shift. Exact after remapping; built as a switch.  
*From its notes:* Lines 911–941: brightness linear, contrast and saturation converted to sRGB, color clamp before LUT. … No global hardware sampler adjustment, preserve existing path off. … Noncubic 3×7×17/one-axis 1×7×17 control also exact after endpoint mapping in ideal arithmetic, singleton expected constant. … Comparison figure synthetic raw vs corrected 33-level ramp, plus error graph.  
*Sources:* [docs.godotengine.org/en/stable/tutorials/3d/environment_and_](https://docs.godotengine.org/en/stable/tutorials/3d/environment_and_post_processing.html#adjustments), [docs.acescentral.com/clf/specification/](https://docs.acescentral.com/clf/specification/), [developer.nvidia.com/gpugems/gpugems2/part-iii-high-quality-](https://developer.nvidia.com/gpugems/gpugems2/part-iii-high-quality-rendering/chapter-24-using-lookup-tables-accelerate-color), [registry.khronos.org/vulkan/specs/latest/html/vkspec.html#te](https://registry.khronos.org/vulkan/specs/latest/html/vkspec.html#textures-unnormalized-texel-coordinate-operations) and 1 more in the notes  
*Where:* [`mathdot/research/color-lut-endpoint-coordinates`](https://github.com/kasherdata/Mathdot/tree/62a826c72b31c7aedf016c78aca5bcff5dde3105/mathdot/research/color-lut-endpoint-coordinates), branch `review/color-lut-endpoint-coordinates`, commit 62a826c72b, 2026-12-29

### Works on paper (5)

<a id="auto-exposure-coverage-arithmetic"></a>
**Auto-exposure spatial coverage arithmetic: source-led CPU witness.** Auto exposure shrinks by 8 with rounding down, so at 1080p only 76 % of the picture counts. Worth checking in any engine with such a chain.  
*From its notes:* This is a visible image/exposure arithmetic investigation, not a renderer patch or a native GPU finding. … Thus a 1920×1080 frame's successive valid allocated extents are (240,135),(30,16),(3,2),(1,1), covering only 1536×1024=75.85% of image in this arithmetic model. … Nominal support 720p 56.89% compute, 0.868% raster; … At 64×64 ideal compute coverage full, odd and common resolutions reveal asymmetry if arithmetic reaches display; any failed controls invalidate receipt.  
*Sources:* [doi 10.1137/0914050](https://doi.org/10.1137/0914050)  
*Related:* [gln-luminance-finite-coverage](#gln-luminance-finite-coverage)  
*Where:* [`mathdot/research/auto-exposure-coverage-arithmetic`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/auto-exposure-coverage-arithmetic), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="focus-centered-physical-dof"></a>
**Focus-centered physical perspective DOF circle of confusion.** Compute lens blur from the distance to the focus plane, which avoids lost digits far away.  
*From its notes:* Narrow Forward+ compute blur-size generation candidate. … This is elementary reversed-Z algebra and compensated focus coordinate evaluation, not a new optical model or a replacement for the bokeh gather. … For represented r∈[0,1], finite 0nf, perspective z reciprocal is linear: 1/z=(1−r)/f+r/n. … Source ordinary max raw error .188px; within ideal /C/≤32, ordinary .000677, long-range .369845, macro 3.06414, public practical 12.0965; split ≤4.19e−6 each.  
*Sources:* [godotengine.org/article/introducing-reverse-z/](https://godotengine.org/article/introducing-reverse-z/), [developer.nvidia.com/blog/visualizing-depth-precision/](https://developer.nvidia.com/blog/visualizing-depth-precision/)  
*Related:* [frontier-skinny-barycentric](math.md#frontier-skinny-barycentric)  
*Where:* [`mathdot/research/focus-centered-physical-dof`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/focus-centered-physical-dof), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="gln-luminance-finite-coverage"></a>
**Auto-exposure luminance reduction: finite pixel measure and complete footprints.** Auto exposure ignores picture edges and reads only a corner of each tile; full coverage for the same number of samples.  
*From its notes:* Priority: restore complete image support in auto-exposure through a narrow render correctness change, independently test metric and temporal behavior. … Or align ceil 8×8 tiles (simpler shared design, changes tile grouping). … For 8×8 full tile use 16 bilinear vs64 nearest fetches, nominal same source sample count as broken current 4×4 lower-right reads. … Odd strips 2×1/1×2 midpoint bilinear times2 or scalar; no spanning tile/texture boundaries.  
*Related:* [auto-exposure-coverage-arithmetic](#auto-exposure-coverage-arithmetic)  
*Where:* [`mathdot/research/gln-luminance-finite-coverage`](https://github.com/kasherdata/Mathdot/tree/10565d1cf8682736d88a520a3ccf77dbca9827f1/mathdot/research/gln-luminance-finite-coverage), branch `review/gln-luminance-finite-coverage`, commit 10565d1cf8, 2026-12-29

<a id="native-layered-dof-fixture"></a>
**Native HDR layered cinematic depth of field fixture.** Depth blur from two separately drawn layers: 78 % less error in the processor test. Prepared for the card, not run.  
*From its notes:* Previous actual CPU study found smooth true-layer circular defocus improved synthetic tone-space RMS 78.35% / worst1% 77.02% / temporal residual 77.55% versus modeled native single-depth blur, while novel noisy covariance and adaptive lens sampling lost. … Expanded layer capture uses H+50 vertical film pixels, wider FOV at same world-to-film scale, exact 25px real guard margin, and 2×/4×/8× linear source raster. … Failure refuses before capture, not silently misaligning layers.  
*Sources:* [selgrad.org/publications/2018_i3d_FHSS.pdf](https://selgrad.org/publications/2018_i3d_FHSS.pdf), [gpuopen.com/manuals/fidelityfx_sdk/techniques/depth-of-field](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/depth-of-field/), [graphics.cs.utah.edu/research/projects/area-restir/](https://graphics.cs.utah.edu/research/projects/area-restir/)  
*Where:* [`mathdot/research/native-layered-dof-fixture`](https://github.com/kasherdata/Mathdot/tree/851bfa2335f9f48c8038d282548c1231f1c939bf/mathdot/research/native-layered-dof-fixture), branch `review/native-layered-dof-fixture`, commit 851bfa2335, 2026-12-30

<a id="output-dither-coupling"></a>
**SDR output dither: chroma coupling, spectral alternatives and scaling order.** Godot's final dithering makes slight color noise; coupling the channels or another pattern reduces it. Default unchanged.  
*From its notes:* Intentionally fixed phase, no animation, after encoded color conversion and immediately before output. … Native integer pixel centers produce integer dot S=171i+231j+201. … New texture-free candidate: XOR the 6-bit Bayer rank with a deterministic hash of 8×8 tile coordinates (and channel if independent); preserves exact permutation 64 levels in each tile, reducing large periodic peaks, but risks tile seams, extra ALU and lower local threshold resolution, no universal advantage.  
*Sources:* [iryoku.com/next-generation-post-processing-in-call-of-duty-a](https://www.iryoku.com/next-generation-post-processing-in-call-of-duty-advanced-warfare/), [cv.ulichney.com/papers/1993-void-cluster.pdf](https://cv.ulichney.com/papers/1993-void-cluster.pdf), [cv.ulichney.com/papers/1994-filter-design.pdf](https://cv.ulichney.com/papers/1994-filter-design.pdf)  
*Where:* [`mathdot/research/output-dither-coupling`](https://github.com/kasherdata/Mathdot/tree/d809967838bdaeb027700a16e9093e0433762b76/mathdot/research/output-dither-coupling), branch `review/grumbus-output-dither-coupling`, commit d809967838, 2026-12-29
