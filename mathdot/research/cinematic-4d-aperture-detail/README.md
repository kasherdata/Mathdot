# Cinematic depth of field: true hidden layers and focused detail

**Recommendation:** quality-first conventional full/partial hidden-depth layers,
smooth aperture convolution and carefully resolved sharp subject; **HOLD**
adaptive rays and noisy sampled covariance corrections. Actual authored synthetic
256×192 images and two moving frames; not native engine screenshots, GPU results,
or claimed photoreal game performance. No engine/PC/main changes.

Cloud board 329ca543aa3904f4911b45afa74a137e6a0056d1 /
d0d7b0f985f9839ba715f19f6ef82da83947efba, no DOF claim (FINAL-PICTURE excludes
DOF). Main bf41ec6f404134866689e719403b9dfd13d73247; ledger f67696bf5ccdf2aa0294187ba9ac1fa6fc1423f2,
failed c7d37281d2a4489cb4f1eae6caff17fdd07e90d5 read. Prior studies:
[fixed-film analytic aperture visibility](https://github.com/kasherdata/Mathdot/tree/review/lens-aperture-correlated-visibility/mathdot/research/lens-aperture-correlated-visibility)
used exact and expensive opaque polygon visibility and group shading, not
full 4D film+lens or this larger detailed scene; [square-aperture SAT covariance](https://github.com/kasherdata/Mathdot/tree/review/aperture-covariance-layered-bokeh/mathdot/research/aperture-covariance-layered-bokeh)
had expensive/refusing evaluation and strong independent-layer baseline for
easy scenes. DOF reciprocal-depth, tail optimization, radial cubature and
diffraction/PSF work remain separate. This tests actual detailed continuous
planar geometry + smooth circular-aperture convolution, not a repeat of the
exact square SAT or analytic clipping.

## Source and public methods

- Actual Mathdot `bokeh_dof.glsl` 48c1b0a3f6438393aecb55214937bce28da0362f lines
  32–66 signed CoC, 126–135 source color alpha carries blur size, 180–210
  circular golden-angle gather, 212–228 composite. Actual source
  [shader](https://github.com/kasherdata/Mathdot/blob/bf41ec6f404134866689e719403b9dfd13d73247/servers/rendering/renderer_rd/shaders/effects/bokeh_dof.glsl#L180-L228).
  `bokeh_dof.cpp` b7b78701c810fd91cdba60b9e1cd0de64d359967 lines 249–285:
  circular always half resolution, quality scales 8,4,1,.5. DEPTH_GAP=0 in
  pinned `bokeh_dof_inc.glsl`. Source-shaped CPU model here uses maximum quality
  .5, supplied physical signed CoC rather than rederive, actual center reads,
  bilinear half-resolution RGBA16F and source gather/composite math; approximate
  CPU arithmetic rather than actual GPU shader or exact native render setup.
  At max blur21.11 px, 444 spiral steps per half-res sample (~111 nominal
  per output pixel plus composite), not native wall-time. This has only
  nearest visible color/depth, no actual hidden geometry.
- [Fuchs et al., Multi-Layer Depth of Field Rendering with Tiled Splatting,
  I3D 2018](https://selgrad.org/publications/2018_i3d_FHSS.pdf) directly
  addresses partial occlusion with real partial multi-layer capture, fragment
  reduction and ordered tiled blending. Strong public engineering approach:
  no need to invent a proprietary renderer or store every layer everywhere.
- [AMD FidelityFX Depth of Field](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/depth-of-field/)
  documents separated near/far gather/opacity composition.
- [Zhang et al., Area ReSTIR, SIGGRAPH 2024](https://graphics.cs.utah.edu/research/projects/area-restir/)
  integrates actual 4D film × lens samples and space/time reuse. We implement
  only deterministic actual rays and independent layer prefiltering, **not**
  Area ReSTIR itself, not a benchmark against that renderer.

## Actual sample scene

Three complete supplied opaque planar cutout/material layers at depths 2.65,
4 and 9. Thin near gold filigree and beads, focused sharply detailed enamel
medallion with narrow ornamental seams, separate perimeter beads and dangling
chain, and far colored glowing lanterns behind the subject. Authored continuous
masks and procedural color variation, no copyrighted assets. Camera/layer
relative pans and focus/near feature motion across two adjacent poses. Color
maps are direct synthetic HDR shading (view-independent), not full physical
lighting, volumetric geometry, specular BRDF, realistic skin/hair or actual
bloom. Lens bokeh is defocus, not a glow postprocess. Primary ray samples
resolve nearest visible actual layer per sample. Far hidden lanterns are actual
authored data, never inferred from pinhole view.

Thin-lens camera focus z_f=4; one circular unit aperture sample (a_x,a_y),
one film jitter (f_x,f_y) ∈[-.5,.5]^2. Projected layer coordinate p+f+k_i a,
k_i=38(z_f/z_i−1), near +19.35849 px, focus0, far −21.11111. The signed
near/far source CoC is opposite sign: native near negative and far positive.
Common aperture across layers is essential to correct correlated occlusion;
compositing independent layer averages is only approximate. Film sampling
matters for sharp subpixel detail independently of aperture. Scene boundary
padding is supplied actual scene content. No temporal resampling/denoising.
Reference is 1024 actual joint 4D samples (average of two independently
scrambled 512-point Sobol renderings), linear HDR then c/(1+c). Reference
scrambles differ .013816/.013780 tone-space RMS, so reference is finite and
noise-limited, not mathematically exact. Scores below are empirical against
that reference. Actual images use sRGB encoding of the same monotonic tone map.

## 1. Direct actual rays and adaptive negative

`python witness.py 0 1` renders both actual complete frames. Default four was
stopped after these two verified frames to prioritize the smooth-layer followup;
no missing frame claim. Direct Sobol sequences project film and lens to
4D; disk radius sqrt(u), azimuth 2πv. Every sample evaluates all three
actual layer functions (constant plane cost), then selects the nearest.
Observed 16-sample base visibility IDs plus 3×3 color-contrast dilation
mark risk for extra actual 112 rays (128 total there). Count every primary ray;
ordinary direct comparable 109-ray prefix. No guard proves unobserved geometry,
and camera movement may change risk. Results:
- Adaptive chooses 82.29/82.35% area, 108.16/108.23 actual rays per pixel.
- Tone-space RMS .035007/.034882 vs ordinary 109-ray .030489/.030294.
- Temporal residual RMS .021479 vs ordinary109 .020910.
- Direct Sobol128 .026016/.025895; complete independent 128-ray-per-layer
  compositing .024900/.025100. Native-shaped .046946/.045180 has smoother
  lanterns but visible foreground/subject edge errors. All ray methods noisy
  at low samples, despite physically plausible sample visibility.
**HOLD** adaptive rays here; previous selective AA quality improvement did not
transfer to pervasive bokeh risk. Visual [frame 0](images/frame-00.jpg),
[frame 1](images/frame-01.jpg), metrics [initial-result.json](initial-result.json).

## 2. Strong practical complete-layer disk convolution

`python covariance.py 0 1`. Supply **actual** near, focused, far visible
textures separately, including those occluded in pinhole. Rasterize analytic
cutouts/materials on 2×/4× subpixel grid over 25-pixel guard margin; use
premultiplied RGB and coverage (opaque far). FFT-convolve each near/far channel
with normalized sampled circular lens disk (discrete approximation); focus
radius exactly0 so no lens convolution. Resolve film box and independently
compose P0+(1-A0)[P1+(1-A1)B]. No new guessed layer. This is a strong
conventional layered baseline, not claimed new graphics algorithm or exact
visibility for arbitrary geometry. In synthetic scene the visible quality win is
clear.

| method | mean RMS across 2 frames | mean worst1% RMS | temporal residual RMS |
|---|---:|---:|---:|
| native-shaped | .046063 | .214292 | .042387 |
| complete smooth layer2 | .013445 | .079827 | .015586 |
| complete smooth layer4 | **.009974** | **.049251** | **.009515** |
| actual joint Sobol256 | .016273 | .053838 | .013274 |
| layer4 + centered joint covariance16 | .017288 | .129119 | .021189 |
| layer4 + centered joint covariance64 | .011783 | .067971 | .013634 |
| layer4 + centered joint covariance128 | .009405 | .044112 | .010580 |

Complete deterministic layered 4× improves **78.35% RMS, 77.02% worst1%,
77.55% temporal residual** against the modeled existing path. Against actual
256-ray sampling lower RMS and temporal noise; reference itself finite as
noted, no claim unbiased superiority. Visually the focus perimeter/beads look
coherent, near gold filigree no longer leaks bright pinhole streaks, and actual
hidden lanterns form smooth circles. [Practical frame 0](images/covariance-frame-00.jpg),
[frame 1](images/covariance-frame-01.jpg), [measured data](covariance-result.json).

### Centered covariance correction loses practical quality

Let T0,T1 be per-ray transmittances, F0,F1 premultiplied layer colors, B far
color; ideal full joint ray E[F0+T0(F1+T1B)]. Marginal means τ0=E T0, τ1=E T1,
P0=E F0, P1=E F1, b=E B. Write C=P1+τ1b. Exact expectation identity:

    E[I] = P0 + τ0 C
         + E[(T0−τ0)(F1+T1B−C)]
         + τ0 E[(T1−τ1)(B−b)].

First line is smooth independent blur; brackets are centered correlations.
Exact if means exact and integrals exact; finite 4× raster means and sampled
residual not exact, variance can be severe around bright lanterns. At 16
additional common rays 1173/1020 negative RGB channels clamped to black
(obvious holes in sheet), 64 still134/102, 128 still21/36. 128 marginal RMS
improvement ~5.7% vs layer4 alone but temporal residual worsens ~11.2%.
Extra actual ray costs and visible negative clamping make all corrected
variants **HOLD**. Do not ship solely because a scalar metric slightly improves.

## 3. Composite at film subpixels before resolve

`python focus_order.py` checks same 4× actual complete layers and same FFT
kernels. Rather than averaging all layers separately over film then composing,
compose at each subpixel then box-average. If focus plane exact and
view-independent, its per-film coverage/color doesn't vary over lens rays;
conditional compositing is algebraically exact for focus/far in absence of
near/far covariance. Actual near/far covariance remains. No extra shades but
changes order/storage. Two independent reference masks with 3055/3124 near-focus
edge pixels plus1200 non-edge random controls, 1024 actual ray samples each.
Focus-edge RMS .011101→.011096 and .011572→.011559, full-image difference
RMS ~.000056/.000062; max tone channel change .00221/.00236. Not materially
visible; preserve correct operation order where already convenient, no
separate feature justified. [Data](focus-order-result.json), [frame 0](images/focus-order-frame-00.jpg).

## Cost and next practical test

At 4× source grid and guard padding, (256+50)×(192+50)×16×3 = 3,554,496
actual plane evaluation sites (72.32 per output pixel) before 8 separate
premultiplied channel FFT convolutions for near/far; focus no blur. At 2×
~888,624 sites or18.08 per output pixel. Additional residual64 evaluates
3×64 plane functions per pixel, not included in base. These are **logical
work counts**, no GPU/CPU timing benchmark. The Python CPU reference processes
all layers, actual game renderer cutouts and shading may be much more expensive.
Full-screen triple 4× 4K RGBA16F layer textures alone are about 2.97 GiB before depth,
blur buffers, prefixes, scene geometry, and compositing. Do not build this
as a universal default or use FFT CPU readback at runtime. A smaller near/far
blur buffer may suffice, retain sharp subject at native or high-resolution;
not tested as such. Primary public tiled splatting and partial layer peel near
occlusion are better practical starting points, especially separately rendered
foreground/subject/far set pieces and cinematic camera mode. Need actual hidden
surface shading and enough layers/guard bands, not fake disocclusion. In
complex geometry, nonplanar/depth variation, multilayer correlated dense foliage,
specular-dependent view direction or thickness, use general proven approach or
actual aperture sampling instead. Prior exact square covariance study retained
difficult/high-correlation counterexamples; don't assume independence exact.

Claude hardware plan only after owner allows: use matched actor-neutral
ornament or actual game character/costume and far lights, actual current
native high-quality DOF, then partial layer capture only at near/focus edges
and strong public near/far layer-separated blur. Compare to many actual
off-axis aperture camera samples (known focal-plane camera shifts, proper
perspective, true hidden geometry, HDR accumulation before tone map) or
offline path reference. Include overlapping hair/foliage, occluded distant
lanterns, near objects crossing subject, mixed depths, sharp focus transitions,
aperture changes, moving subject and camera, highlights, and no-near controls.
Measure actual run-time full frame & VRAM on Vulkan/D3D12, correct depth/alpha
edges and no lost detail, temporal tail/visual sheet; user accepts adjustable
quality cost, no FPS claim. Direct native implementation requires PC/Claude,
no production changes here.

All images are actual CPU sample renders. Source tests run using NumPy/SciPy/
Pillow in cloud in memory; JPEGs verified against original SHA256 after
GitHub storage. No PC/GPU/native engine executed. 
