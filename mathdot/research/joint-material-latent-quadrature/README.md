# Joint normal/roughness/color mip filtering with separated GGX multiple-scatter compensation

Baseline 80acbce3de5f80060be41e9946275293a84d410a; refreshed Cloud Claude board including TOGETHER-TEST and FLUTED-PANEL-CHECK; standalone research. No engine/main/PC/claimed files. **Continuation of root's existing [rank1 latent shading quadrature](https://github.com/kasherdata/Mathdot/tree/review/grumbus-rank1-latent-shading-quadrature/mathdot/research/rank1-latent-shading-quadrature), NOT a new quadrature theorem.** Related prior actual Smith reference: review/grumbus-ggx-multiple-scatter-azimuth (55d8d2d...). Primary sources [LEAN Mapping](https://userpages.cs.umbc.edu/olano/papers/lean/), [Toksvig](https://www.tandfonline.com/doi/abs/10.1080/2151237X.2005.10129203), [GGX specular AA](https://www.jp.square-enix.com/tech/library/pdf/ImprovedGeometricSpecularAA.pdf), [Kulla–Conty compensation as documented in Filament](https://google.github.io/filament/Filament.md.html).

## Distinct extension: multiple scattering and cheap split
Native Forward+ scene_forward_clustered.glsl:2377–2392 gets DFG and compensation; scene_forward_lights_inc.glsl:282–295 multiplies specular by energy compensation. Existing multiplier not changed (F82 untouched). Reference here deliberately uses standard reciprocal Kulla–Conty additive model, not actual GPU native nor exact multilayer random walk. The E(α,μ) table is copied numerical data from prior original Monte Carlo witness (4×8 samples, α=.15,.45,.8,1; μ² bin centers; interpolated); test and reference use exactly same table. E clamp at table limits and effective isotropic alpha for anisotropic control are explicit approximations. Reference integrates finite authored local BRDF shading at spatial 512/256 points, no hidden microgeometric shadowing or geometric-normal energy guarantee. Do not claim physical multiple-scatter parity across arbitrary authored normal perturbation.

Known author single scalar z generates continuous joint slope, roughness α and RGB F0 via functions mat(k,z). Existing positive Gaussian quadrature matches first three moments at two nodes, no arbitrary normal/color fitting. For Kulla additive scattering, separate sharp single-scatter BRDF and broad multiple-scatter energy: either evaluate both at two nodes, or two single-scatter evaluations plus one mean-material energy lobe. Three extra linearly-filterable scalar moments, author decode metadata and reliable rank1 guard, DFG lookups per node; no GPU timings. Author knows rank1, not inferred from moments and no generic arbitrary texture assumption. Nonlinear authored decoder and independent hidden second latent negative controls.

## First experiment
Five 1D synthetic material fields, four footprint widths, twenty translating phases, twelve moving light/view configurations (4800 queries). Direct point response linear RGB. Baselines ordinary mean normal/material, isotropically broadened GGX, LEAN-inspired diagonal slope variance plus intrinsic alpha² anisotropic GGX (NOT actual original Ward-based LEAN implementation), two equal-size sorted-latent conditional mean BRDFs, two conditional broadened BRDFs, two-node quadrature, two naïve spatial samples. Each two-node variant shades twice, not equal GPU cost. Anisotropic control variance scale=1 not optimized; no universal baseline win. Reference gap 256 vs512 max 1.5e-5 affine1,8.35e-6 affine2,.00224 nonlinear2,3.52e-5 independent second latent,2.19e-6 fixed roughness. Temporal error is error in consecutive-frame change (each footprint-width sequence reset).

|Family|Anisotropic broadened RMS|2 conditional means|2 broad means|2 Gauss nodes|
|---|---:|---:|---:|---:|
|Affine 1|.08004|.01779|.02165|.00250|
|Affine 2|.03602|.00776|.01026|.00199|
|Nonlinear scalar|.02104|.00907|.00898|.00876|
|Two independent latent|.06243|.04375|.05097|.08342|
|Fixed roughness/control|.00302|.00067|.00066|.00029|

Known affine fields motion RMS .00128/.00108 vs conditional mean .00707/.00257. Nonlinear temporal regression versus broadened split; hidden second latent severe regression (guard compulsory). No claim of exact footprint integral except actual discrete two-state root result.

## Second experiment: energy lobe independently
Five families ×480 new probes, 256-point reference, 128-point moments. Isolate multi-scatter-only error, compare single mean material and two-node quadrature; same shared E table. Also report overall two single-scatter + two multiscatter vs two single-scatter + one multiscatter node.

|Family|MS-only one node RMS|MS-only two nodes RMS|Full2 total RMS|Split1 total RMS|
|---|---:|---:|---:|---:|
|Affine1|.001867|.000026|.002210|.003130|
|Affine2|.002915|.000021|.002040|.003359|
|Nonlinear|.000749|.000235|.007697|.007639|
|Hidden second latent|.000799|.002654|.090904|.091332|
|Fixed roughness|.000119|.000011|.000202|.000192|

For verified affine joint materials, the broader energy lobe itself benefits strongly from correlation-aware sampling (73×/138× smaller ideal fixture error); single averaged compensation is insufficient for high quality in these cases. For nonlinear/fixed roughness the total error nearly unchanged or slightly improves using one broad lobe (accidental cancellation possible), meaning cheaper specialist variant possible with explicit material classification and future held-out scene benchmark. Hidden second latent remains HOLD. No native hardware or source implementation. Further tests should include continuous physical Smith multi-scatter reference on high-curvature materials, accurate DFG table, texture compression and bilinear/trilinear metadata, actual scene visibility, spectral conductor/real dielectric. No display-side energy guarantee; local reciprocal positive lobe may not account for shading-normal geometry globally. Reproduce node witness.mjs and split-scatter.mjs.
