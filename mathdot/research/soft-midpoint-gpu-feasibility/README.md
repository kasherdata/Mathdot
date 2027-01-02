# Isolated midpoint solver GPU feasibility (not an implementation)

**HOLD for separate hardware and precision validation.** The existing Mathdot
flesh compute shader (mathdot_flesh.glsl blob879e8ab288454a26be23b49d187dd492bd3761bf
and host mathdot_flesh_3d.cpp blobc253004e7b2a0b4e3be40a4adafcaff652988cad)
uses indirect cell/point compute dispatch and readback, but is a different
physical solver. The new isolated midpoint tetra solver is currently CPU,
with verified dense and isolated sparse CPU test candidates.

## Calculated actual fixture/precision findings
Exact authenticated first-step and N4 topology, independently reconstructed
405 nodes,1536 tetrahedra,1134 free DOFs,38,954 structural CSR entries.
Sorted original-order scalar ILU0 has 122 forward and 122 backward
dependency levels; a single small body has low parallel occupancy at
individual levels. Ideal F64 CSR payload471,988B vs F32 316,172B; F64 copied
LU311,632B, GMRES64 basis589,680B, not measured peak or GPU timing.
F64 state/residual oracle original1.316065822e-6 N. Rounding all state
scalars to F32 then evaluating the identical residual in F64 gives
2.960841012e-6, narrowly exceeds unchanged strict 2.9575e-6N.
Output-only F32 rounding2.935970854e-6; recompute represented midpoint/velocity
using F64 from rounded endpoints2.297086116e-6. Rounding is not a GPU
execution and not proof of general F32 failure; preserve authoritative state
and true residual/work/geometry in sufficient precision. Do not change
acceptance to accommodate storage or use an F32 estimate in place of the
true residual. Reproduce with witness.py and exact seed/firststep/fixture pins.

## Primary references and engineering gates
[Vulkan features](https://docs.vulkan.org/refpages/latest/refpages/source/VkPhysicalDeviceFeatures.html)
lists shaderFloat64 as a feature; check actual support and enabled state.
[Double atomic support](https://docs.vulkan.org/refpages/latest/refpages/source/VkPhysicalDeviceShaderAtomicFloatFeaturesEXT.html)
is distinct, avoid relying on atomic add through deterministic element
output and node/row gather. D3D12 capability has separate
[DoublePrecisionFloatShaderOps](https://learn.microsoft.com/en-us/windows/win32/api/d3d12/ns-d3d12-d3d12_feature_data_d3d12_options);
validate actual DXC path, not Vulkan inference. Standard [GLSL.std.450](https://registry.khronos.org/SPIR-V/specs/unified1/GLSL.std.450.html)
log operation has precision restrictions; constitutive log(J) must not be
replaced by float log. Potential double implementation from ordinary
range reduction x=2^e m, m in [1/sqrt2,sqrt2], y=(m-1)/(m+1);
log(x)=e log2 +2 sum y^(2j+1)/(2j+1), j=0..9. Analytic remainder below
8.23e-18 in reduced range, excludes finite rounding and reconstruction;
validate separately if needed, no shader yet.
[GPU FEM local assembly/gather](https://pmc.ncbi.nlm.nih.gov/articles/PMC4156132/)
and [mixed-precision GMRES refinement](https://doi.org/10.1137/17M1122918)
are established approaches; no novel theorem. No guarantee accelerator
improves single-body or game FPS.

Suggested staged sequence: finish native CPU and physical conditions; replace
unnecessary dense assembly with exact stable direct CSR assembly on CPU first.
Then isolated F64 linear-only GPU candidate on the same120 initial tangents
and10 actual nonsymmetric controls; true infinity residual 1e-8 max(rhs,1e-12)
and old no-fallback constraints; no conjugate-gradient substitution for
nonsymmetric full Newton tangent. Compare standard CSR SpMV and deterministic
reductions before matrix-free alternatives; ILU0 is sequential so batch
independent characters at each level, test explicit block-patch/multilevel
preconditioners separately. Matrix-free needs separately justified
preconditioning and true transpose action for merit. For larger GPU path,
assemble per-element 12×12 output into deterministic CSR gather, or 12
action values/tet deterministic node gather, separate state and scratch
commit buffers and preserve owner/RID/no-write-on-refusal. No host sync every
iteration, no global spin waits; explicit dependent compute dispatch barriers.
Mixed precision may use lower-precision approximations inside linear solver
only when F64 original true residual and geometry/work gates remain intact.
Benchmark ordinary direct-sparse multithread CPU versus GPU for 1/2/4/8/16/32
bodies under same scene loads, alternating repeated samples, GPU timestamp
and end-to-end CPU/transfer/render costs separately, real card memory and
frame time. No actual hardware or performance finding yet.
