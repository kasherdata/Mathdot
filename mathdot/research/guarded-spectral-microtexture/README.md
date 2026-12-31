# Guarded sparse spectral microtexture — research only

A narrow authorable low-storage material microdetail representation; no engine changes, no GPU measurement, no photorealism or arbitrary-image reconstruction claim. Distinct from previous variance mip and binary joint-material filtering.

Primary background: Cook and DeRose, *Wavelet Noise*, SIGGRAPH 2005, https://graphics.pixar.com/people/derose/publications/WaveletNoise/paper.pdf ; Lagae, Lefebvre, Drettakis, Dutré, *Procedural Noise using Sparse Gabor Convolution*, SIGGRAPH 2009, https://graphics.cs.kuleuven.be/publications/LLDD09PNSGC/LLDD09PNSGC_paper.pdf . Both motivate frequency-aware procedural appearance and anti-aliasing; neither is this proposed sparse authored periodic Fourier representation. The underlying Fourier/sinc identity and triangle-inequality bound are standard mathematics, not a new mathematical theorem.

## Derivation and scope

Define a real scalar procedural pattern as a constant plus explicitly authored finite real cosine terms a_j cos(2π k_j·x + φ_j), where k is a 2D integer frequency vector in normalized periodic UV units. For a pixel's **affine parallelogram box footprint**, uniform over x+s u+t v, s,t∈[-1/2,1/2], direct integration gives exactly each cosine times sinc(π k·u) sinc(π k·v), where sinc(0)=1. Works on rotated/sheared boxes and wraparound without lookup, and attenuates narrow microdetail according to footprint orientation. A perspective-varying footprint, EWA, normal-map normals, stochastic shading, lighting or nonlinear material response are not modeled.

Keep the largest 8 absolute amplitudes. Since |sinc|≤1 and |cos|≤1, sum of absolute discarded amplitudes is an unconditional absolute error upper bound for any center and footprint. For authored coefficient quantization to binary32 (frequency integer exactly representable), add per kept term |a−â| + |â| min(2,|φ−φ̂|), from the Lipschitz bound of cosine. This accounts for stored coefficients only, not GPU arithmetic/range reduction. The constant is 0.5 exactly here. The sum is an offline certificate, allowing a single asset-level decision: accept only if ≤0.005; otherwise retain ordinary texture. Do not clamp results silently or infer sparse coefficients from arbitrary raster assets; for physical [0,1] channels separately enforce amplitude sum ≤0.5 or formulate a bound for the authored range. This test covers scalar procedural linear data before clamping or shading. No frequency fitting, no arbitrary raster guarantees. For accepted authored patterns with small integer frequency, 4×float32 per term (kx,ky,a,phase), plus mean: 68 B for 4 terms, 132 B for 8 terms, excluding material descriptors versus ~87 KB for 256² R8 mip chain before block compression. The texture fallback is not free if retained in addition. Runtime cost is up to 8 cosine evaluations plus two sinc factors per term, potentially expensive despite low storage. Actual GPU arithmetic, derivative handling, texture cache and ALU benchmarks must decide.

## Numerical result (binary64)

Six independent synthetic pattern families, fixed PRNG seed, 1,200 held-out randomly centered periodic footprints per family (axis widths 2^-10 to 2^-2, independent aspect ratios, random rotation and shear). Direct full authored spectral sum is the continuous reference. An independent 128² midpoint integration cross-check of 79 selected small footprints agreed within 3.17e-6; this is not an interval-certified quadrature bound. Baselines sample actual periodic point-sampled 64² or 256² grids, recursively average mip levels, use periodic bilinear + trilinear LOD from maximum edge extent. A second stronger 256² reference competitor uses up to eight trilinear taps along the longer edge (approximate anisotropy, not Godot's exact hardware filtering). All baseline results are CPU emulations. Report mean absolute error against analytic continuous reference, not a real-world texture or GPU.
 
Accepted: weave and brushed (4 terms), lowdetail (3), layered (8 of 10). Rejected: dense (8 of 40) and edge-like finite harmonic series (8 of 25). The rejected examples would have exceeded tolerance in 690 and 570 queries respectively, demonstrating why uniform gating is essential. Zero tail-bound and quantized-coefficient-bound violations across all 7,200 queries (1e-12 numerical slack). Exact math on the represented families is the source of the accuracy gain: we are not recovering unknown higher-resolution detail from pixels.

Layered maximum error 0.00186, mean 0.000247 vs 256² trilinear mean 0.021705 and anisotropic emulation 0.007759; approximate motion-error on a fixed subpixel UV translation 0.00004076 vs trilinear 0.001559. Weave/brushed errors are negligible in binary64 because all terms retained; anisotropic competitor mean 0.010087 and 0.008610. Float32 storage quantization is tested by storing amplitudes/phases with Math.fround then evaluating in binary64 (no shader math claim). The ungated rejected dense/edge candidates lose information; no blanket use.

```json
{
  "weave": {
    "terms": 4,
    "stored": 4,
    "tail": 0,
    "quantization": 2.4378041186568967e-8,
    "certified": 2.4378041186568967e-8,
    "accepted": true,
    "quantizedMax": 1.3979628121774113e-8,
    "quantizedViolations": 0,
    "oracleCount": 14,
    "max": 2.220446049250313e-16,
    "mean": 1.3183898417423733e-17,
    "baseline64": 0.03539265379094942,
    "baseline256": 0.016999931192272177,
    "anis256": 0.010086893152268848,
    "violations": 0,
    "ungatedFailures": 0,
    "temporalCandidate": 2.3268424224435574e-17,
    "temporal256": 0.0025399698765078724,
    "oracleMax": 0.000003165306018404479
  },
  "brushed": {
    "terms": 4,
    "stored": 4,
    "tail": 0,
    "quantization": 1.656294807054648e-8,
    "certified": 1.656294807054648e-8,
    "accepted": true,
    "quantizedMax": 1.1484836470732063e-8,
    "quantizedViolations": 0,
    "oracleCount": 17,
    "max": 1.1102230246251565e-16,
    "mean": 1.40165656858926e-17,
    "baseline64": 0.02507999464637007,
    "baseline256": 0.014082003501212735,
    "anis256": 0.008610042477050937,
    "violations": 0,
    "ungatedFailures": 0,
    "temporalCandidate": 2.285209059020114e-17,
    "temporal256": 0.0014544569095336578,
    "oracleMax": 0.0000031502956323037345
  },
  "layered": {
    "terms": 10,
    "stored": 8,
    "tail": 0.002,
    "quantization": 3.578794202697333e-8,
    "certified": 0.002000035787942027,
    "accepted": true,
    "quantizedMax": 0.0018599570142279198,
    "quantizedViolations": 0,
    "oracleCount": 13,
    "max": 0.0018599678020431165,
    "mean": 0.0002465763570217539,
    "baseline64": 0.027781210859692363,
    "baseline256": 0.021704677766307436,
    "anis256": 0.007759118806083782,
    "violations": 0,
    "ungatedFailures": 0,
    "temporalCandidate": 0.00004075960251420157,
    "temporal256": 0.0015590289736380704,
    "oracleMax": 0.0000013746229057254311
  },
  "lowdetail": {
    "terms": 3,
    "stored": 3,
    "tail": 0,
    "quantization": 8.272358387249781e-9,
    "certified": 8.272358387249781e-9,
    "accepted": true,
    "quantizedMax": 6.014400089071614e-9,
    "quantizedViolations": 0,
    "oracleCount": 7,
    "max": 0,
    "mean": 0,
    "baseline64": 0.014888755426198982,
    "baseline256": 0.01490430753060019,
    "anis256": 0.0017612466468293635,
    "violations": 0,
    "ungatedFailures": 0,
    "temporalCandidate": 0,
    "temporal256": 0.00008659089320354178,
    "oracleMax": 1.4874472209491785e-8
  },
  "dense": {
    "terms": 40,
    "stored": 8,
    "tail": 0.25600000000000017,
    "quantization": 9.49324766140643e-9,
    "certified": 0.25600000949324786,
    "accepted": false,
    "quantizedMax": 0.09631412852080873,
    "quantizedViolations": 0,
    "oracleCount": 14,
    "max": 0.09631412933783562,
    "mean": 0.01127431352779203,
    "baseline64": 0.010666998178342444,
    "baseline256": 0.007682747260474589,
    "anis256": 0.003085685103626895,
    "violations": 0,
    "ungatedFailures": 690,
    "temporalCandidate": 0.0007007213373463483,
    "temporal256": 0.0004823995290152577,
    "oracleMax": 2.694768630462363e-7
  },
  "hardedge": {
    "terms": 25,
    "stored": 8,
    "tail": 0.13096794036001747,
    "quantization": 3.385466272716813e-8,
    "certified": 0.1309679742146802,
    "accepted": false,
    "quantizedMax": 0.05075588907261874,
    "quantizedViolations": 0,
    "oracleCount": 14,
    "max": 0.05075588753332738,
    "mean": 0.009930873754887793,
    "baseline64": 0.020959350712553258,
    "baseline256": 0.019575277594653086,
    "anis256": 0.0037735582229304235,
    "violations": 0,
    "ungatedFailures": 570,
    "temporalCandidate": 0.0005924349054684343,
    "temporal256": 0.00046929644613519635,
    "oracleMax": 2.5995072583384626e-7
  }
}
```
 
Recommendation: eligible for limited opt-in authoring investigation only, particularly repeating cloth weave, machined/brushed surface tint and designed geometric microdetail. Require real shader f32 numerical bounds or conservative refusals, small-coordinate/range reduction handling, real material and scene tests, comparison with native anisotropic filtering and execution-time/cache/VRAM accounting, no automatic replacement or photorealism claim.

Reproduction: run `node experiment.js` (plain JS, no deps).
