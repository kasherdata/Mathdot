# Authored textured area emitters: positive LTC region mass and bounded color

Research only, baseline 80acbce3de5f80060be41e9946275293a84d410a. No source/PC/main/board changes. Cloud claims refreshed incl TOGETHER-TEST. Sources: [Heitz et al. 2016 LTC](https://eheitzresearch.wordpress.com/415-2/); [Peters 2021 BRDF importance sampling](https://cg.ivd.kit.edu/publications/2021/linear_lights/peters2021-brdf_importance_sampling_for_linear_lights-paper.pdf); [JCGT 2022 free-form LTC area lights](https://www.jcgt.org/published/0011/01/01/). The earlier actual table-coordinate discrepancy is assumed corrected here, not reimplemented: review/grumbus-relief-glossy-ltc-residual.

## Actual source and domain

`servers/rendering/renderer_rd/shaders/area_lights_inc.glsl:13–25,87–126,260–339` uses an un-clipped transformed form-factor vector to estimate texture coordinates and mip LOD, with 2 explicit mip samples, then premultiplies alpha; integral is separately horizon clipped. `storage_rd/texture_storage.cpp:3621–3710` builds R8G8B8A8 UNORM atlas, initially copies sRGB view and subsequently Gaussian-blurs each mip; `storage_rd/light_storage.cpp:1153–1159` supplies max mip. The analytic experiments use explicitly authored **piecewise-constant, positive linear emitted color** on 32² cells (emission units may exceed one; equivalently divide by a common power then multiply light intensity outside). No bilinear texture reconstruction or alpha/sRGB equivalence is claimed. The illustrative box mip proxy in witness is size-normalized, orientation-consistent fixture, not native Gaussian atlas or LOD parity. Keep existing look on default. Physical source and texture integration are separate.

## Positive region measure

For corrected LTC inverse A, let W(R) be normalized transformed clamped-cosine solid angular mass of an authored rectangular region, computed by horizon-clipping and exact spherical polygon edge moment. W≥0 and additive. For positive RGB constant texel color c, integral is Σ W(texel)c. For partition of regions R, replacing by representative mean m_R gives exact ideal-channel bound
`|I_c - Σ W(R)m_{R,c}| ≤ Σ W(R) max(|min_R,c-m_R,c|,|max_R,c-m_R,c|)`.
Witness uses max channel for joint bound, greedy largest contributor splits into four. Stop only under explicit error budget, else optional bounded approximation with reported error or fallback. A smaller interval is possible using per-channel min,max and midpoint; do not confuse authored linear-radiance error with display error. No scene visibility assumed, no unknown occluder. With exact authored relief geometry earlier clipping permits replacing W by visible-region mass for each region, but cost and this extension are untested. F32/Hill approximation/quantized atlas require outward allowance or separate verification. For nonconstant bilinear source use analytical extrema over subcell and recursively subdivide or sampled residual, not exact piecewise-constant parity.

## Results: actual LTC DDS, exact polygon mass

120 moving view/source cases, five patterns, roughness .025–.7, actual corrected table; physical Fresnel amplitude omitted for LTC test. All mass sums agree within 2e-15; ideal bound no contradiction. 65/257 region evaluation caps, stop at .003 absolute RGB bound. Strong uniform-area + LTC cosine mixture QMC comparator at same numerical work count (4 spherical edges/region vs sample, NOT equal GPU cost). See results.json.

|Pattern|65 region RMS|257 region RMS|65 mixture RMS|65 passes/24|257 passes/24|
|---|---:|---:|---:|---:|---:|
|colored panels|0.01266|0.0004166|0.08680|8|14|
|emissive ring/bar|0.01598|0.0007781|0.06939|6|11|
|smooth gradients|0.001912|0.0003594|0.02561|8|13|
|checker|0.0005255|0.0001337|0.1644|4|8|
|tiny bright panel|0.00008884|0.00008884|0.06690|24|24|

**Strong exact alternative:** offline equal-color horizontal runs merged vertically. Colored panels only 7 rectangles; tiny bright panel only 5. Direct exact region integration agrees with fine reference within 4e-15; ring/bar 85 rectangles, checker/gradient 1024, so dense HOLD. This simple authored segmentation beats the generic tree for suitable shapes and is recommended first. Tree storage (child offsets plus mean/range) and region queue divergent traversal are extra; no global replacement of 2 atlas fetches. Constant full emitter one region exactly. 

## Physical GGX reference (independent formula, ideal F=1)

60 more probes, 12 per pattern; actual corrected table amplitude, direct exact correlated Smith GGX. Independent shifted 12288/24576 sample LTC-residual reference convergence all under .003 (max .000759). Compared ordinary area/LTC-mixture 192 direct samples, bounded tree65 alone, and residual192 + tree65. Physical errors RMS:

|Pattern|direct 192|tree65 (LTC fit approximate)|tree65+residual192|
|---|---:|---:|---:|
|colored panels|0.03419|0.01133|0.01147|
|emissive ring/bar|0.04993|0.009459|0.01016|
|smooth gradients|0.01330|0.001425|0.002285|
|checker|0.06359|0.009763|0.003474|
|tiny bright panel|0.05265|0.0004119|0.0002534|

Residual has extra work and can worsen approximate results by breaking accidental cancellation; no physical GGX error certificate, no VNDF/optimal emitter distribution comparator here. Physical reference uses high-resolution numerical convergence, not exact interval. For dense and defocused textures, current Gaussian atlas is likely cheaper. Next test actual authored stained glass/neon rectangular region lights versus source atlas, interpolated texture and VNDF+texture importance sampling; only opt-in quality.

Run Node20+ scripts at their paths in checkout; they read original engine LTC DDS files directly. All deterministic and no dependencies. No engine/native/hardware changes or performance claim.