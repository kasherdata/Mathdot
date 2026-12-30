# Authored periodic weave — isolated 24KB warped direct hardware fixture

**Status:** offline compile/parser and numerical preflight pass; actual GPU acceptance pending. Silk-like authored material is the promising practical candidate. Linen modest, velvet normal-only wins, narrow glint/flat/curved/phase-unresolved materials remain outside this quality tier. No actual PC/GPU run, no native engine material or source changes, no rendered real garment, no claims regarding measured cloth or frame time.

This review branch intentionally descends from exact prior research commit 332ce8ebb03d98fb7c5d596a2c6321923dc57c9b (review/authored-weave-compact-conditional). Generator imports unchanged reference sources in mathdot/research/authored-weave-halfvector-transport and authored-weave-compact-conditional. The fixture adds only its own directory; no integration with main/workboards or reserved engine files. Source pin for current native discussion 80acbce3de5f80060be41e9946275293a84d410a (read only).

## Texture selection and physical target

64×64 actual synthetic heightfield samples: opaque 2×2 periodic envelope of crimped warp/weft top yarns, analytic local normals/tangents/color/area, direct anisotropic GGX with height-correlated Smith and local diffuse plus authored Charlie-like fuzz, fresh geometric shadow ray marches. Whole-phase averaged outgoing radiance for unit incident illumination. No actual measured fibers, layering/transmission/multiple scattering, curvature across footprint, arbitrary texture content or phase synthesis. Prior shader/method reference and caveats in research branch.

Factorization (same prior physical reference):
    Dbar(H) = sum_j area_j D_j(H)
    R(H,D) = [sum_j area_j D_j(H) visible_j(V) visible_j(L) G_j(V,L)] / Dbar(H)
    L_spec = F(V·H)/(4 N·V) * Dbar(H) * R(H,D)
R in [0,1] exact in positive physical sampled model; other RGB components are diffuse/fuzz effective BRDF and multiply N·L. Restore Fresnel analytically, separate sharper Dbar half-vector map. 4D coordinates Htheta,Hphi,Dtheta,Dphi. To ensure all interpolation corners have physically positive macro cosines, with a=cos(Htheta), b=sin(Htheta)*abs(cos(Dphi)), rho=hypot(a,b), maximum physical difference angle dmax=acos(.12/rho)-atan2(b,a), coordinate u=Dtheta/dmax. This chart warp does not establish accuracy or applicability on arbitrary geometry. Guard stable H/D poles using direct atan of vector component lengths, angles wrap Hphi 2pi, Dphi pi. At singular difference (V nearly L) set canonical azimuth; at half pole similarly stable.

Selected actual archived 24,408-byte direct table layout, stride (3,3,2,2): Htheta [0,15,30,45,60,75,83.10789742]°, Hphi every30°, u [0,1/3,2/3,1], Dphi every30° modulo180. RGBA16F 12×7×24 layer array per profile. R=positive normalized spec residual and GBA=RGB rest. Dense R16F mass map 90×46 per profile, Htheta every2°, Hphi every4°. Total 16,128+8,280=24,408 bytes per material, actual half pack regenerated with original subsample and mass_map functions. Already selected for silk by prior training-only adaptive grid; same original coarse layout for linen/velvet. No factorized rank4 implementation in this fixture (prior rank4 21KB, 16 runtime terms, retained for separate evaluation). Runtime shape: one array sample for each of four difference corners (hardware bilinear H axes), manual difference-weight bilinear, one dense mass read, analytic F/cosines/warp. This is 5 vector/scalar reads, not a measured performance improvement. Original Gram uses r16 silk 1536 or r8 linen/velvet384 terms (plus rest), high memory; cannot claim speed without timing.

Native current source distinction: servers/rendering/renderer_rd/shaders/scene_forward_lights_inc.glsl lines62–75 anisotropic D/V, 271–295 alpha squared/aspect, Schlick and energy compensation. For anisotropic case native visibility form .5/(NdotL*sqrt((alpha_t TdotV)^2+(alpha_b BdotV)^2+NdotV^2)+NdotV*sqrt(... for L)) is algebraically the **same height-correlated Smith** as archived reference G/(4 nv nl). Independent CPU local-geometry control across 361,400 valid samples max relative 6.46e-16. Scalar spec .075/.045/.03 implies native scalar F0 replicated RGB gives f90=1 from native clamp; match intended spec-only model on exact intrinsic local axes. Rotate tangent to align larger alpha with native major anisotropy; perceptual roughness=(alpha_t alpha_b)^.25 and anisotropy=(1-min/max)/.9, values in fixture_header. Native isotropic Hammon fast V (lines57–60) is distinct; native energy compensation/Burley/area/IBL/half saturation/artist sheen differ. Flat bypass; no false generic native shader equivalence, no need swap to isotropic fast V inside this authored anisotropic transport. Actual engine material table must match chosen local BSDF rather than applying an extra GGX or normal map on top and double-counting. Generic native normal maps remain useful.

## Offline numeric evidence

Exact prior generated source/data, 3 profiles with prior 128 heldout Sobol pairs + 40 chart pole/seam/reciprocity probes + 48 moving-light pairs each. For each represented float32 direction, reference normalizes and fresh ray marches heightfield. Macro min(Vz,Lz)>=.25, authored flat homogeneous periodic far-field only; 151 per profile admit, 65 grazing refuse. Additional ten hard refusal queries (unknown phase/curvature/material provenance, narrow and flat unsupported profiles, fractional ID, mismatched spec, grazing, NaN, nonunit). Total 658 queries, 453 admitted and 205 refused.

| Candidate relative L2 on admitted expanded sets | silk | linen | velvet |
|---|---:|---:|---:|
| 24KB direct ideal packed | 6.47% | 3.91% | 3.41% |
| hardware-shaped 8-bit sampler simulation | 6.47% | 3.91% | 3.42% |
| same actual microgeometry normals no heightfield shadows | 16.04% | 4.00% | **2.44%** |
| homogeneous macro GGX/fuzz | 508.75% | 45.96% | 26.31% |
| older half-angle table + rest | 8.56% | 2.99% | 4.81% |
| high-cost archived Gram + rest | **2.73%** | **.875%** | **.729%** |
| generous 20-lobe fitted macro spec + old rest | 31.51% | 9.21% | 11.56% |

Macro fit reproduces prior strong fit procedure, training first64 included in aggregate quoted metric (optimistic to macro). Extreme glint probes may make macro large; not a typical real cloth visual quality number. No claim surpassing measured cloth methods. Velvet normal-only better and cheaper: bypass. Linen small benefit vs normal-only, old half and Gram better: optional if real garment improves. Silk clearly better than normal-only and older half at compact memory, but expensive Gram still higher quality; user decides trade-off after real frame tests.

40 seam/pole/reversed probes each: silk4.46%, linen3.46%, velvet2.10% direct L2; 48 moving-light sweep 55°: silk5.66%, linen3.44%, velvet2.42%. SVG expected-sweep is numerical color strips and luminance plots from real synthetic reference and half lookup, not actual GPU or real asset. No claim about all continuous seam or temporal behavior.

Represent packed data inputs exactly, CPU float32-rounded shader-shaped model plus 8-bit subtexel nearest simulated weights: all guards agree, zero numeric failures, maximum error/allowance ratio .313262. Actual profile L2 6.4686%,3.9074%,3.4154%. Shaderc status0, 14,916-byte SPIR-V, official Godot4.8 --check-only parser exit0. Actual sampler/device/interpolation rounding not verified. Texture precision allowance: if one whole subtexel (1/256) coordinate grid step each axis, bilinear error <= (max adjacent deltas per axis sum)/256 for each packed channel, maximum across four D-layer corners. Dbar error analogous. Propagate spec via |Dhat Bhat − D B| <= ΔD+D ΔB for clamped B in [0,1], scaled by F/(4Vz); RGB rest scaled Lz. Add max(2e-5,3e-4*abs(reference)) engineering tolerance for FP32 operations/coordinate math, not rigorous GPU rounding proof. No interpolation/sampling certification beyond stated model.

### Fresh physical refusal controls

Actual 64² silk geometry, 32 broad heldout pairs:
- Two locally planar charts tilted +/-5°,15°,30°,45°, projected-area average using actual local geometry and independent charts (no mutual occlusion). Using central planar **exact reference** already differs 2.80%,13.38%,38.10%,59.24% respectively. Thus curved footprint cannot be handled simply with central normal/angle warp. Need resolve actual chart footprint or refuse.
- Using full tile average instead of 64 samples of a .25×.25 subpatch at four phase locations yields 69.85–76.65% L2; this is not a near-field cloth method. Author must resolve actual phase or establish prior periodic averaging error bound.
- 2° half-elevation mass map on 63 nongrazing directions: narrow max relative19.15% (prior full compact narrow worst query >100%), silk max2.61%, flat .486%. Narrow spec/glint can alias despite valid warp; refuse unsupported narrow profile. Flat physical native macro already exact; table unnecessary. Actual profile selector must honor known authored geometry and axes, not rely merely on cosine or shader ID.

## Files and commands

generate.py regenerates original tables from inherited prior source with NumPy/SciPy. OPENBLAS_NUM_THREADS=1 python generate.py > generated.txt; split DATA_BEGIN/END JSON into fixture_header.json (profiles,query_count,quality,axes) and corresponding *.b64 payloads direct_rgba16f, mass_r16f, queries_f32, expected_f32. Actual generated bytes already committed, no rebuild needed on PC.
- controls.py: actual geometry and independent native visibility algebra negative controls.
- preflight.mjs: Node rounded FP32 and 8-bit sampler model; executed same algorithm against actual bytes in V8. Re-run locally via node preflight.mjs. compile_shader.py optional Linux libshaderc offline.
- weave.glsl/run.gd/project.godot isolated compute RenderingDevice test. RGBA16F array 72 layers ×7×12, R16F array 3×46×90, each layer uploaded separately. Periodic U repeat and nonperiodic V clamp, center-correct texel coordinates; array layer noninterpolation. Byte data all little endian. Input 12 floats per query; outputs 12 floats (RGB/status, mass/R/rest.rg, rest.b + zero pad). Expected rows23 incl outputs, reference RGB and component sampler allowances. Refusals status0/-1 sentinel. 
- results-generator.txt, results-controls.txt, results-preflight.json, results-offline.txt, expected-sweep.svg (CPU chart). 
- godot --headless --path . --script res://run.gd --check-only checks parser only. Do not confuse with actual device execution.

## Actual PC test gate (when explicitly using GPU)

Open isolated project via target engine executable, not the game or engine source; example PowerShell:
    $godot = "C:\path\to\mathdot.exe"
    & $godot --path . --rendering-method mobile --rendering-driver vulkan --editor --import --quit
    & $godot --path . --rendering-method mobile --rendering-driver vulkan --script res://run.gd
    $LASTEXITCODE
For D3D12-capable actual Mathdot build, repeat with --rendering-driver d3d12 and save output/readbacks separately. Confirm actual backend and device printed (fallback not D3D12 verification); graphical-capable import required. **No --headless hardware claim.** Recognized software renderers and unavailable RD/format fail with code2; verify physical GPU manually. Do not silently change formats.

Prospective success: WEAVE_DEVICE actual authorized GPU, warnings/errors reviewed; WEAVE_COUNTERS admitted453/refused205, failures0, worst_allowance_ratio<=1; WEAVE_FIXTURE_RESULT code0. Per-profile actual GPU relative L2 no more than CPU baseline + .01 absolute, and every component within numeric allowance. Preserve stdout, fixture readback user://weave_fixture_readback.bin and summary user://weave_fixture_summary.json (printed globalized readback path). This is five-read isolated fixture, not frame performance. Need actual authored sleeve/garment tests with local tangent orientation, phase-aware mips, coarse/fine range selection, seam motion and one vs many lights; compare native normal-map, compact, and higher-cost Gram at equal scene and real GPU budget. Default off; no universal replacement. Avoid unsupported narrow, flat, curved, near-field, unknown or nonperiodic materials even if fixture passes.

Primary public source references as in prior math study: Irawan/Marschner woven cloth https://www.cs.cornell.edu/~srm/publications/TOG12-cloth.html; Rusinkiewicz half/difference coordinates https://www.cs.princeton.edu/~smr/papers/brdf_change_of_variables/; Lawrence/Rusinkiewicz factored BRDF https://gfx.cs.princeton.edu/proj/appear/. Not copies/reimplementations of those complete renderers.
