# Renderer-only authored droplet silhouette/coverage fixture (SOURCE ONLY)

This is a standalone Godot project validating the mathematical model in review/spherical-cap-droplet-coverage (e3498054ad4cc0c2e2e2eab2d97623941b42b007). No engine or default material edits. It deliberately depicts monochrome silhouettes of normalized ideal spherical-cap droplets on a planar periodic toy substrate; NOT a wet material BRDF, actual skin, refraction, shadow or game appearance simulation. Read the earlier paper citations and domain proof there. This fixture exists to test shader FP32 behavior and guard/fallback, not to claim photorealism.

## Files / running

- project.godot, main.tscn, main.gd and droplet_fixture.gdshader: independent CanvasItem ShaderMaterial rendered into a 768x672 SubViewport; no imported assets or plugins.
- expected_reference.js: independent binary64 CPU ray-sphere sampler using an intentionally larger fixed neighboring lattice search, plus analytic cap area. Run node expected_reference.js > expected_reference.json to regenerate expected data; 128x128 and 512x512 pixel-center grids for 12 authored cases; takes roughly tens of seconds on hosted JS (not local GPU).
- expected_reference.json: exact generated expected route, analytic area and CPU ray sample counts. 8 fast eligible cases and 4 trace fallback cases (including near separation and deliberate overlap).

Run on a machine with actual graphics display/driver and Mathdot or Godot 4.x executable, e.g.:
    godot --path PATH_TO_THIS_DIRECTORY --rendering-method forward_plus -- --output=ABSOLUTE_OUTPUT_DIRECTORY
Repeat with --rendering-method gl_compatibility if desired. Default project uses GL compatibility. Do not use ordinary --headless with dummy rendering; it cannot verify GPU readback and may not produce frame_post_draw. Use a timeout at process level and verify driver/adapter in JSON. Default output user://droplet_fixture, optionally --keep-open after checks. Output atlas.png and report.json; stdout JSON and exit 0 only when all checks pass, exit 1 otherwise. Inspect application stdout for shader compile failures. This branch is **source-only and has NOT been run in native Godot or on a GPU**; compiler, readback and driver behavior are outstanding, not inferred from CPU results.

## What the fixture tests

Left 128x128 panel directly ray-intersects cap spheres at every substrate cell pixel. White=one hit, magenta=overlapping projected silhouettes, black=miss, red=bounded search refusal. Right panel for eligible cases shows area-equivalent green coverage bar (not actual optics). If conservative geometry guard does not pass, right panel uses the same explicit ray geometry, no fake clamped area value. CPU trace loops a larger neighbor range; shader searches exact geometric bound of ray segment across cap height plus unit radius, with explicit 10x10 limit and red unsupported signal. Shader gate requires authored cap domain, clear separation margin 1e-4 times geometry scale, uses flat-footprint specialist where safely applicable and projected minimum-separation check otherwise. It is conservative engineering FP32 margin, not formal interval arithmetic.

Numerical result strip: 16 black/white bits encoding round(coverage*65535), avoiding gamma/HDR readback ambiguity; separate route bit and fixed black/white calibration. Native script compares:
- calibration and selected route vs expected metadata;
- explicit GPU pixel counts vs independent CPU grid128 (tolerance 12 pixels out of 16384 for near-tangent arithmetic) plus overlap counts;
- fast encoded value vs double analytic expected (tolerance 8/65535) and high-resolution independent grid512 union coverage (0.0025 absolute tolerance);
- zero measured multiple-hit pixels in eligible cases;
- rejected route exactly reproduces right-panel trace bit-for-bit class colors and returns zero diagnostic coefficient (not an actual zero-coverage approximation);
- red unsupported pixels, failed readback or missing artifacts fail validation.

CPU expected data computed and sanity-checked before publishing: fast eligible analytic vs grid512 agree to <0.0001 coverage on authored cases; near-threshold margin refuses deliberately; overlap counterexample analytic naive sum .872665 vs CPU union .667629, another clamped sum1 vs actual .781242. The latter physically overlapping configurations are stress controls, not realistic coalesced droplets. All source is local toy geometry, no real game assets.

**Gate:** Native shader compilation, visible atlas, actual device readback report zero failures on hardware before even considering broader authored material integration. No visual-quality or GPU timing claim. Real wet optics still requires reciprocal Fresnel/refraction and actual surface placement. No main, source engine, or PC changes made to prepare this standalone fixture.
