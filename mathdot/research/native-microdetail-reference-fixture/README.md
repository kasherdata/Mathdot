# Native periodic microdetail reference (synthetic)

This is a small, standalone Godot/Mathdot project for comparing authored procedural detail under motion and varying pixel footprint. It is not an engine-source change, new texture synthesis algorithm, arbitrary texture recovery, or production game test. The paired halves are identical authored phase/material/color with different sampling only. The left depicts ordinary point sampling by default, or 16 midpoint evaluations when `compare_point` is false. The right uses four analytically averaged local affine phase cells (four centers, not four ordinary samples).

## Reproduce headless

Copy `fixture` into its own temporary folder and use isolated writable XDG_DATA_HOME, XDG_CONFIG_HOME, XDG_CACHE_HOME if desired. Run with trusted local executable:

```sh
godot --headless --path fixture --script validate.gd
```

Expected `NATIVE_MICRODETAIL_REFERENCE_CHECKS=81 FAILED=0`, exit 0, no native script/shader errors. The validator loads a real Shader resource and PackedScene, instantiates the ColorRect and actual ShaderMaterial, validates the shader type/default scene parameters, and obtains the five native reflected uniforms. A dummy renderer exposing no uniforms yields 80 CPU/resource checks instead, so **81** explicitly indicates successful reflection for the tested versions. It evaluates corresponding math with scalar double-precision GDScript and independently evaluates a dense midpoint numerical reference (192² and 384² points). The script does not render or read GPU pixels, compile driver shaders or time shaders. Shader resource parse and reflection are not GPU execution.

For 24 affine tests (random-like deterministic rotations, zero and tiny frequencies to >=33 rad/pixel), max analytic error vs exact box average 2.22e-16. For 24 mixed-term quadratic phases, midpoint reference convergence within 3.2574e-5; four local affine averages vs dense reference RMS .0008965345; ordinary point RMS .70105944; 16 ordinary midpoint RMS .23768538. All finite, in[-1,1] and within the conservative mixed-phase error bound plus reference quadrature tolerance. This is a deliberately high-frequency stress set, not a broad material quality result. Results are identical in two fresh matched native runs SHA256 97a00fb078a8dad109d4d8ee1ecd5f2f39eeff0011d6f2cbcffd64d2cd410881 and one stock Godot 4.8.official.6b1d9928d run. JSON reports `results-matched.json` and `results-stock.json`.

## Visual/GPU check on PC

Run the fixture as a standalone project normally (not headless), in Compatibility. The default scene (`main.tscn`) displays moving sinusoidal stripes with mild mixed quadratic bend, left/right comparison, and labels. To compare 16 midpoint evaluations, toggle ShaderMaterial `compare_point=false` in the editor, then run. To freeze phase, toggle `animate=false`. `cycles` 1–1400, `curvature` 0–1600 and `angle` ±3.14 bounded numeric values (shader clamps). Zero curvature isolates the exact affine family. Resize the window / vary frequency and curvature while examining temporal flicker, loss of contrast when patterns surpass pixel resolution, precision artifacts, and GPU timings. Take screenshots or captures at identical viewport, parameters and phase; compare to an independent dense image reference for quantitative acceptance. This fixture uses unlit RGBA color; it does not model normal maps, roughness, light interaction, perspective/curved UVs, mipmap derivatives at geometry edges, nonlinear textures or TAA.

## Mathematical scope

At the pixel center UV, the shader computes screen-space UV derivative vectors *before* splitting the display into paired halves. For pattern phase 2π(f d·p + b p.x p.y + m), each analytic 2×2 subcell uses phase and analytic gradient at its center, integrating its local affine approximation against a uniform box, using safe `sinc(x)=sin(x)/x`. The argument in each coordinate is gradient dotted with the corresponding pixel derivative divided by four. Affine phase exact mathematically; mixed-curvature remainder bounded by |b'|/64 in normalized pixel coordinates for the scalar CPU case. The shader uses finite-precision GPU floats and the actual geometry/pixel transform, so CPU accuracy bounds are not shader float guarantees. Additional trigonometric/gradient overhead means equal center evaluations are not equal time, and the shader is not validated on a GPU yet.
