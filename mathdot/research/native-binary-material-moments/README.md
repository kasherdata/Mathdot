# Native Radeon binary material coverage compute probe (HOLD full renderer)

Follow-up to [joint-material-mip-moments](../joint-material-mip-moments). Research-only isolated RenderingDevice compute kernel using actual Radeon RX9060XT, Vulkan1.4.367 Forward+, exact validated 128² warped RG16F table from `../warped-native-dfg/warped-rne-128.rg16f` SHA256 a836f50c18221de03c99b7d550937feba42ec2be0867fc5198531c2e4f16ccc8. Native GPU math tested, **not** instrumented engine full surface shader, real scene appearance or texture importer. No default or engine changes.

Two authored linear-RGB constant palette classes, one linear coverage p, shared known normal, same roughness for one-lobe moment path; mixed class roughness requires two distinct evaluations, including a per-roughness radiance sample. Actual hardware linear-clamp sampler of warped DFG coefficients, FP32 Schlick/GGX direct and multiscatter response, Lambert term, positive synthetic roughness-dependent sky proxy (not native sky/probe convolution). Guard refuses differing normals, zero/out-of-range roughness, common path roughness mismatch, disabled authoring flag. Refused output uses ordinary exact same GPU arithmetic. SSBO 8 vec4 input, 4 vec4 output, push mode0 validates both, mode1 ordinary only, mode2 candidate only. The same output bytes written for timing. Input fractional coverage is **prepared CPU float32 data**, not yet actual material mask sampling. See previous material mip study for independent base footprint filtering and sRGB negatives.

## Reproduce

Copy this folder into a fresh local Godot project with project.godot matching this example, verified warped LUT above. Run:
```sh
node prepare.mjs warped-rne-128.rg16f .
godot --path . --rendering-method forward_plus --rendering-driver vulkan --audio-driver Dummy --resolution 320x180 -s res://pilot.gd -- validate
node analyze.mjs oracle.json output.bin
python prepare_timing.py .
godot --path . --rendering-method forward_plus --rendering-driver vulkan --audio-driver Dummy --resolution 320x180 -s res://pilot.gd -- timing
```
Do not use a dummy/software renderer. Output files are synthetic local; use a new disposable directory per run. The first GLSL draft used reserved `common` (compile failed); committed shader renames to `moment_common`, compiled correctly. Fixed 4096 actual cases, repeat readback byte-exact, setup 150.119ms; two mode0 submission/sync measurements .372/.103ms (not benchmarks). Independent CPU arithmetic evaluates actual float32 inputs as numbers, two separate physical class lobe evaluations as target; common-lobe analytical identity independently verified q double max4.15e-16. Hardware interpolation rounding differs slightly, so normalized oracle thresholds fixed in advance.

## GPU validation

All 4096 cases finite, status exact, 2048 refused results exactly ordinary, no >.001 worse normalized truth errors, no CPU/GPU agreement error over .002. Worst candidate agreement across eligible groups .00002874. Reported error is max channel abs delta/(1+max abs truth), average over direct/env per case.

| 512 cases each | ordinary mean error | candidate mean error |
|---|---:|---:|
| Bright equal roughness | .03066494 | .000001590 |
| Dark equal roughness | .00047105 | .000000346 |
| Mixed class roughness (two independent lobes) | .04602371 | .000002136 |
| Random equal roughness | .00878777 | .000001228 |

Refusal four families 2048: identical ordinary exactly; independent oracle discrepancies only 1–3e-5 worst due FP32 and sampler precision. No real game visuals or broad optimizer claim.

## Timing

Per family 262,144 replicated synthetic input cases (same traffic), two warmed paths and 16 alternating submit/sync wall time per mode; single local RD, actual GPU device confirmed. Medians ordinary→candidate ms: common .196→.1955; two-lobe mixed .229→.227; refusal .232→.233. Within measurement noise/SSBO-bandwidth regime; **not** a measured frame-speed win or proof of zero rendering overhead. Real direct/IBL shader may carry distinct costs, mixed roughness needs two separate sky/probe samples, exact authoring scope and actual texture importer must be verified. Do not globally enable; investigate explicit binary authored material helper with true mask mips and actual surface shader before any engine promotion.
