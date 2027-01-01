# Capped quadratic phase laboratory — native preview fixture

Standalone opt-in Godot project, not a production renderer patch. Open fixture/project.godot to compare a fixed 16-center affine estimate (left) against capped hybrid affine/first-residual-corrected analytic averaging (right). Both halves use the same fixed synthetic 80×45 grid of normalized local pixel-polynomials; this is a per-sample numerical model with smoothly varying authored coefficients, NOT a continuous image whose phase Hessian is reconstructed from derivatives. Red tint marks right-side refused certification: it explicitly falls back to fixed-16 affine. Disable show_refusal to see untinted fallback. Uniforms bounded: frequency 0..110, curvature 0..180, angle ±3.14; animate toggles coherent phase shift. Increase curvature to reveal refusals. The grid and divider are diagnostic; no claim of antialiasing arbitrary textures. Derivatives of continuous UV for divider coverage precede branch and grid discontinuity.

The hybrid uses the ideal-arithmetic .02 absolute-error bound (tiny comparison margin, NOT a floating-point certificate), dyadic n=1,2,4, weighted costs n² affine and 2n² corrected, stable sinc derivatives from series below .1 and closed derivative identity otherwise. If no eligible method meets bound, explicit uncertified fallback. Identical palette, display clamp, no proof GPU floats meet CPU bound. Source is self-contained, no resources beyond the fixed local scene and Shader.

## Reproduction

Use a trusted Godot binary with isolated writable XDG_DATA_HOME, XDG_CONFIG_HOME, XDG_CACHE_HOME (or a fresh sandbox copy). Headless command:

    godot --headless --path fixture --script validate.gd

Expected NATIVE_PHASE_CAPPED_CHECKS=189 FAILED=0. Native scene/shader resource load, material binding, expected uniform values and five-name shader reflection are verified. Scalar GDScript (binary64) tests 60 deterministic polynomials, independent composite 4-point Gaussian quadrature references at 20 and 32 subdivisions. 43 accepted, 17 refused/fallback; 10 affine, 33 corrected. Accepted max observed error .007907924, max reference convergence difference 4.50391e-6; fixed-16 affine RMS .0134683 versus hybrid .0123008. No errors from either matched isolated run; deterministic JSON identical. Headless parser/reflection and CPU reference checks only; no actual driver shader compile, GPU rendering, frame timing, temporal visual assessment or shader-float correctness claim.

A real-GPU comparison should measure cost and screenshots on the user's PC, not regard this synthetic visual grid as an arbitrary material validation workload. The actual target material needs known curvature and a cost/refusal gate; no engine defaults changed.

Stock Godot 4.8.stable.official.6b1d9928d also passed 189/189, zero failures; results-stock.json is byte-identical to results-matched.json. Tested matched binary Mathdot v4.8.stable.custom_build.edf98d6e8 twice.
