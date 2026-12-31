# GGX offline baking: split and transformed quadrature

Status: **strong CPU numerical candidate; GPU integration and actual full LUT held out.** This is an offline scalar isotropic Smith height-correlated, Schlick-basis A/B integration, not an engine BRDF change. Source reference is Bosun MathLab's [GGX convergence witness](../../bosun-mathlab/ggx_convergence_witness.mjs) (blob ea16428fa184d9bfaa76040cfe4acba28a4d2943). For the visible-normal sampling comparisons, see Eric Heitz, [Sampling the GGX Distribution of Visible Normals](https://jcgt.org/published/0007/04/01/) (2018), and Dupuy & Benyoub, [Sampling Visible GGX Normals with Spherical Caps](https://doi.org/10.1111/cgf.14867) (2023). The transformed quadrature is an independent coordinate substitution with standard Gauss-Legendre integration.

For NDF CDF u = sin²(y), slope t = alpha tan(y). Split the y integral precisely where the valid reflection azimuth changes from full to partial to none, clip azimuth to valid reflection, and smooth each panel with y=lo+(hi-lo)sin²(pi*s/2). Extra logarithmic end panels resolve grazing and extremely smooth surfaces. For m panels and budget B choose n=floor(sqrt(B/m)), so m*n²<=B. Finite arithmetics and tested convergence, not a certified uniform error bound.

Reproduce: `node run.mjs > results.json`. Root independently reran all 177 pairs, original 60 and held-out 117 including cos(view)=.0001, roughness=.001 through .999. Reference 48→96 order max change 2.13905e-9; 96→192 on ten worst/representative pairs max 8.76795e-11. Original independent outgoing-direction measure cross-check in Bosun witness.

| Integrator | Evaluations/case cap | Max abs channel error | Mean per-case max abs error |
|---|---:|---:|---:|
| Hammersley NDF | 2048 | .01716023 | .00427028 |
| Hammersley NDF | 32768 | .00428504 | .00089245 |
| Heitz VNDF | 2048 | .00061597 | .00011664 |
| Spherical-cap VNDF | 2048 | .00052526 | .00007986 |
| Two-panel quadrature | 512 | .00008093 | .00001094 |
| Log-panel quadrature | 2048 | .00000181680 | .00000017178 |
| Log-panel quadrature | 4096 | .00000033168 | .00000002223 |
| Log-panel quadrature | 8192 | .00000003840 | .00000000268 |

All fixed 4096 cases <1e-6, at actual 3757–4096 geometrical evaluations. Warm 177-case JS CPU lane (optimized equivalent baseline hoisting view/roughness terms): H32768 4670/4766/4710 ms versus log4096 297/301/282 ms, H2048 247/275/264 ms, log2048 145/145/152 ms. Not native timings, unequal cost per evaluation; do not claim GPU performance or visual fidelity. Previous real GPU compensated reductions address rounding, not this estimator error. Next: fixed offline Vulkan FP32 implementation compared against this independent float64 reference; retain ordinary reference and negative controls. Need test full LUT, interpolation, quantization, extremely smooth and grazing, portability, no default engine change.

Hybrid negative control: accept two-panel 1024 only when paired 512/1024 differ by <=1e-6, otherwise use log4096. 112/177 accepted, mean2917.40 calls (26% less than fixed robust), maximum error5.162e-7. Threshold1e-5 accepted130 but yielded error1.80329e-5; **difference check alone is not an error certificate**, fallback per-case can exceed budget. Fixed robust method is the safer next candidate.
