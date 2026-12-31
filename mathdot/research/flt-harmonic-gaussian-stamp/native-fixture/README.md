# Standalone native-GPU acceptance fixture (unexecuted)

This is a source-only future fixture for the harmonic Gaussian stamp research. No hardware execution or shader compilation was available/performed in this pass. It uses a local RenderingDevice compute shader, not a renderer/material change. A native run must report device identity, shader compilation/import and actual code exit status. Do not report PASS from CPU preview.

## Exact scope

Coordinates normalized by authored stamp width; m=integer 0..12; input L=(l11,l21,l22) is a bounded finite lower-triangular Gaussian footprint factor, 0<=L11,L22<=32 and |L21|<=32, |x|,|y|<=20. Thus S=L L^T is PSD, including rank1 or delta. Determinant S formed as (L11 L22)^2, stable even rank1. No arbitrary covariance matrix is accepted; no clipping, wrapping or nonlinear response: nonzero flags refuse. Nonfinite fields refuse. Shader returns all-zero output and status0 on refusal, caller must use ordinary chosen fallback. Positive controls direct 8×8 GH of original stamp and strong conditioned 8×8 GH polynomial quadrature, separate outputs; the direct baseline need not match exact expectation for wide footprints, only its independent CPU reference. Mode0 writes all three. Mode1 recurrence only, mode2 conditioned GH only, mode3 ordinary GH only; all share common setup. This is not a comparison to hardware mip filtering.

cases.json contains 1,280 eligible cases across 5 covariance families (256 each isotropic, rotated, near-delta, wide, rank1), including all m, plus 128 explicit invalid/refusal cases (clipped, unsupported, negative factor diagonal, too high/fractional m, factor or point out of bounds). F64 references computed after float32 quantization of input L, using independent GH quadrature. TOL fixed 2e−4 absolute on candidate and conditioned paths, and 3e−4 for raw GH; per family output required. Prior ad hoc Math.fround emulation of shader formulas on all 1,280 valid inputs showed max errors4.0e−7 candidate,4.34e−7 conditioned,4.23e−7 raw. This is merely preview, not actual native execution or guaranteed GLSL arithmetic. The case generator is provided; use frozen cases.json for acceptance. No thresholds may be widened after observing results without noting failure.

## Suggested future invocation (only on authorized device)

From fixture directory, using a Vulkan-capable Mathdot/Godot executable (replace `mathdot` with path):
```
mathdot --headless --editor --path . --import
mathdot --path . --rendering-method mobile --rendering-driver vulkan -s res://run.gd
```
A headless Vulkan-enabled path may also work if local RenderingDevice is available; if unavailable, log explicit failure rather than switching silently to CPU. `run.gd` quits automatically. Exit0 only after all validity/accuracy checks; exit1 mismatch; exit2 setup or shader failure. Print JSON report and capture actual exit status. Timing mode dispatches 20,480 valid queries per run, 12 alternating forward/reverse order over three methods, includes CPU submit/sync and GPU execution, not hardware timestamp; report medians with device. No native timings or shader compilation in this research branch. Existing renderer and default unchanged.
