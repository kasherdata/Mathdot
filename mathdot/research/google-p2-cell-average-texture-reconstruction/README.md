# Google P2 — inverse cell-average texture reconstruction (REJECT general)

Public pinned source `google-deepmind/formal-papers-2021` at `44d59df0aa601f2129f6a1eab8d44caedfddbccc`. Ten selected identities absent from all 60 checked central Google-P2 README studies; 3,291 returned lines including overlapping line 260 and a supporting definition file. Prior directly matched subset 1,490/2,748, +10 proposed distinct (1,500); wider historical 4,793/11,003 remains unreconciled. This is source screening, not Lean proof verification.

## Ordinary method first and calculated test
The source 2112.10119 gives an inverse cell-average stencil: the point estimate is an average plus weighted even centered differences of orders 2r. Coefficients for r=1…5 are −1/24, 3/640, −5/7168, 35/294912, −63/2883584, exact on the specified polynomial class. Independent root verified the pinned coefficients. The first term is exactly the ordinary 3-tap unsharp stencil `b + (2b − left − right)/24`. A 5- or 11-tap version has higher polynomial order, not recovered lost information. Exact frequency-aware inverse sinc on the known smooth signals is an ordinary stronger reference.

`verify.js` uses 24 original 128-center signals (3,072 samples), analytic unit-width averages and actual center values; 8 each smooth sinusoids, steps, subtexel pulses. Display mapping is continuous sRGB code 0–255, no actual rendered visibility claim. Root independently ran the supplied deterministic witness and reproduced the reported values. RMS display codes:

| family | raw mean | ordinary3 | high5 | high11 | ordinary3 clipped | high5 clipped | high11 clipped |
|---|---:|---:|---:|---:|---:|---:|---:|
| smooth |4.15621|.76757|.18934|.005486|3.83637|3.83004|3.82970|
| step |4.68245|4.60502|4.62349|4.66991|4.52339|4.47192|4.42290|
| pulse |6.61571|6.63471|6.68220|6.77856|6.60762|6.59167|6.56757|

Local clipping uses the three adjacent averages. It prevents local excursions, discarding nearly all smooth gains. Raw 3/5/11-tap step excursions 17/31/80, pulse 24/40/87. High11 worsens the sharp and pulse families without clipping; clipping improves these slightly at more taps but is worse for known smooth signals. No artifact or strength may be inferred from generic AI-generated textures. The exact ambiguity is decisive: `f±(x)=.5 ± .45 sin(2πx+π/2)` have identical averages .5 in every unit cell centered at an integer, but opposing center values .95/.05. No reconstruction from only those averages distinguishes them. Moreover, ordinary minification seeks an area average, not a point sample.

**REJECT general runtime/mipmap or pseudo-high-resolution reconstruction; HOLD offline known bandlimited authored assets where point reconstruction is actually desired.** No actual renderer, GPU, asset benchmark, or new feature.

## Selected source anchors
Path convention `arxiv/<id>/Papers/arxiv_<id with dot replaced by underscore>/<file>.lean`. All original windows L1–260. Additional windows explicitly noted.
- 2105.14098 `BSplineInterpolation` 4c7af490ef9370c2ae195320ce2b0644870e6281 L205–234 (partition, affine/quadratic bias).
- 2104.11659 `OrderReduction` 5d6e246994942e6620790de370d85606511091c9 L50–56,245–260 (interpolation defect).
- 2102.03306 `SplinesGaussian` 692ff1b2e2f3b3efb12989f64980319b7b53c1a7 L83–126 (smoothing prior).
- 2102.09128 `SobolevInterpolation` f4513691095f0235033bc3883a12e75213499aea L24–48 (derivative-dependent bound).
- 2106.12347 `SplineSegmentation` 804828cb4ec6490ee5c409afa518dd3d6f9875ff L20–52,72–145 (refinement requires data).
- 2108.06627 `Interpolation` 3feb3ac2a32cc129c41381b76876ae7cc8c15ced L19–58,100–116 (local interpolation remainder).
- 2112.10119 `CellAvgPoint1D` 9c36329d73a72ecd40311c3daf23fe73c3576561 L28–54,260–650; L311–320 system, L343–348 coefficients, L628–650 polynomial exactness. Supporting same-identity `Defs` d6b5d974ae50d7019c213de6052e94348202f59a L73–81,209–225 (centered difference and box mean).
- 2106.05714 `HyperbolicKernel` 5441c813ca36202f5e1ee7fae037fff3449b58a7 L30–58,194–235 (smooth RBF).
- 2104.07738 `AppendixKernels` 84c2898e0db4e4baec440d86459a0c3ee361d134 L22–61,240–251 (local kernel moments).
- 2108.09396 `SphericalRBF` bc13fa1ba584c2a497a718f12564b0e8f97428d4 L41–58,165–175,200–217 (geometry-specific nullspace).
