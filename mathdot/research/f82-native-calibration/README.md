# F82 Forward+ native calibration — research-only, GPU pending

Current source at b12e263964488771882c1e6f0c2a857d3883a2e7; existing BaseMaterial3D metallic_f82_enabled defaults false and must stay false. Existing `mathdot/checks/metal-fresnel/` measured spectral/llvmpipe checks, and warped-DFG F82 compatibility smoke, do not establish independent integrated native Fresnel truth. This fixture isolates the current authored F82 path. No engine changes.

## Physical and implementation references

Synthetic physically admissible RGB optical constants (n,k) in reference.mjs, not measured named metals or spectral colorimetry. Exact unpolarized conductor Fresnel evaluated over 6 incidence cosines .05,1/7,.25,.5,.75,1, 5 roughness values .15,.3,.55,.8,1. Derived F0 and F82 in linear RGB; no inspector sRGB conversion needed for ShaderMaterial Forward+. Physical optics formulas follow standard complex-index reflectance (e.g. Lazányi/Szirmay-Kalos 2005 https://naos-be.zcu.cz/server/api/core/bitstreams/c2d8b0a7-9947-4458-98e3-d3f8df920153/content ; Hoffman 2019 https://doi.org/10.2312/mam.20191305); exact conductor formula independent of F82 polynomial.

Direct isolated directional light, camera orthographic +Z, incoming direction L=(2c√(1−c²),0,2c²−1), patch shader normal N=H=(√(1−c²),0,c). Then c=L·H=V·H=N·V=N·L. Render mode ambient_light_disabled makes energy compensation 1 (scene_forward_clustered.glsl:1222,2379); white F0=1 same material geometry/roughness calibrates actual GGX D,G and irradiance. Pure metallic eliminates diffuse. HDR linear ramp, repeated capture, adaptive light intensity for white in .08–.7. Check shader light direction orientation by white calibration and expected Fresnel angle response; if calibration fails do not score. Roughness grid tests parity despite ratio cancellation.

Environment constant white sky, no directional light, white F0=1 calibration. Independent Gaussian quadrature over GGX transformed half-vector distribution, clipped valid light hemisphere, Schlick geometry weighting as current DFG/ABC bake (not correlated-Smith physical multiple scattering). For each material integrate true conductor F(c) and multiply F0-based approximate energy compensation 1+F0(1/B−1), matching engine convention. This is a controlled numerical physical-Fresnel target, not exact physically complete light transport or new rough radiance prefilter. 30 cases q32/64/128 converged max8.94e−9. Direct expected legacy Schlick vs corrected analytic bounded polynomial. Environment corrected parity uses actual stored ABC atlas bytes (float32, bilinear sqrt coordinates) independently from physical quadrature; optional actual safe/warped legacy AB table for off parity; raw default dynamic DFG is reported against physical only, not assumed equal to an oracle.

Source refs: servers/rendering/storage/metal_f82_inc.glsl (analytic coefficient clamp, metalness weighting, sqrt atlas coordinates); servers/rendering/renderer_rd/shaders/scene_forward_lights_inc.glsl:286–297 (native half-vector direct); forward_clustered/scene_forward_clustered.glsl:2383–2389 (ABC environment with F0 multiscatter); mathdot/checks/metal-fresnel/make_f82_lut.py (legacy Schlick geometry). All direct full-metal F90=1. Negative controls zero metallic, conditional sentinel, toon, unlit, disabled spec, clearcoat, vertex, white; mixed metallic intentionally not scored as bare metal physics. StandardMaterial property default-off and explicit setter tested. No area, omni/spot or Mobile/Compatibility scope; those need separate tests.

## Reproduce native GPU (not headless)

From repository root using a compiled Mathdot binary:
```sh
godot --path mathdot/research/f82-native-calibration --rendering-method forward_plus --rendering-driver vulkan --resolution 1280x720 --script probe_direct_colocated.gd -- direct /absolute/direct.json
godot --path mathdot/research/f82-native-calibration --rendering-method forward_plus --rendering-driver vulkan --resolution 1280x720 --script probe.gd -- env /absolute/env.json
node mathdot/research/f82-native-calibration/analyze.mjs /absolute/direct.json /absolute/env.json /absolute/repo
```
The included project explicitly holds safe/warped DFG false, does not change global defaults. To isolate DFG baseline, duplicate disposable fixture directory and change only rendering/reflections/sky_reflections/mathdot_warped_dfg=true (both F82 variants in same scene). Analyzer recognizes actual logged flags and repository LUT. No need to edit engine or game. Keep outputs outside repo. Reference regeneration: `node reference.mjs > reference-recomputed.json`.

Implementation gate predeclared: actual Vulkan Forward+, HDR float/half capture, measured linear ramp <=.003, repeat <=.001, each white RGB in [.05,.8], no NaN/negative, all negative controls absolute linear delta <=.001, direct F/actual ABC-on ratio parity <=.006, optional safe/warped legacy ratio parity same. Review native warnings/errors separately; shader compile warnings are not passes. If no negative control checks fail and all parity matches, implementation converges; **physical superiority is distinct**. Strict all-channel gate no regression; practical gate no error worsening >.005 and nonworse mean/max each material family. No claim until actual render.

CPU truth already disproves universal improvement even at ideal implementation: all five synthetic family mean/max improve, but 12/90 direct channels regress (3 >.005),104/450 env channels regress (16 >.005); low-F0 env52/90 regress. Mid-F0 direct mean absolute .07458→.00606, env .03400→.00259. Thus permanently opt-in, no blanket metal change, do not lower test gates after looking. Measured physical data and user-authoring choice still needed. Native parity and physical error reported separately.

## Timing

Four separate launches ABBA per mode (timing-direct-off, timing-direct-on, timing-direct-on, timing-direct-off; analogous timing-env). Same 28 fixed tiles, same optical inputs, same c=.25 rough=.55, 120+120 warm frames then 240 viewport GPU samples, no concurrent workload. Use `node timing.mjs <8 JSON paths in direct ABBA then env ABBA order>`. Report per-run medians and ABBA paired mean; hold if increase >max(.05ms,5%). This is synthetic tile workload and not real-game timing; GPU timings must be positive and same adapter. Verify identical driver and viewport externally. Frame time/VRAM effects in a varied scene still pending. No actual GPU here.

## Co-located direct calibration correction (v2)

The first actual Radeon run exposed invalid side-by-side direct calibration (controls diverged massively; environment atlas parity .000489573 remained good). Forward+ `scene_forward_clustered.glsl:1202,1354` computes fragment view as normalized negative vertex even for orthographic camera. At camera z=5 and offset ±4.44, the side-by-side view directions differed drastically; using custom normal relative to view did not preserve the fixed directional lamp half-vector. `storage_rd/light_storage.cpp:764` confirms light direction is camera-transformed local +Z, so the original direction formula was correct.

Replace **direct only** launch with:
```sh
godot --path mathdot/research/f82-native-calibration --rendering-method forward_plus --rendering-driver vulkan --resolution 1280x720 --script probe_direct_colocated.gd -- direct /absolute/direct.json
``
The original probe.gd is byte-identical and must still be used for environment and timing modes. Do not use the old side-by-side direct mode. New direct probe swaps every material on the same QuadMesh instance at world origin, camera z1000/far2000, identical 5×5 pixel center, light basis and tuned white energy held fixed per angle/roughness. Warm all variants; capture two repeats per material, recheck white before and after, and use an unshaded geometry cosine diagnostic at the same center (L·H, N·V, N·L should each equal c within .001). HDR ramp and all original thresholds unchanged. Analyzer now rejects old direct metadata and enforces geometry/white lock checks. No native rerun claim.
