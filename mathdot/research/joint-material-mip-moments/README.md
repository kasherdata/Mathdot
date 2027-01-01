# Joint material mip moments and authored binary material coverage — research / HOLD

This is an original numerical experiment using established nonlinear material-filtering ideas, not a claim of a novel BRDF. Goal: fine painted metal inlay, chips, fabric decoration or contrasting material regions should not become a physically different fictitious material when minified. A pixel footprint can average outgoing radiance rather than independently averaging nonlinear material parameters. Public primary literature: Bruneton & Neyret, *A Survey of Nonlinear Prefiltering Methods for Efficient and Accurate Surface Shading*, [DOI 10.1109/TVCG.2011.81](https://doi.org/10.1109/TVCG.2011.81); Heitz, Nowrouzezahrai, Poulin & Neyret, *Filtering Non-Linear Transfer Functions on Surfaces*, [DOI 10.1109/TVCG.2013.102](https://doi.org/10.1109/TVCG.2013.102), [author PDF](https://cim.mcgill.ca/~derek/files/heitz_tvcg.pdf). The present experiment specializes filtering to the existing Mathdot/Godot Forward+ Schlick/GGX coefficients.

## Source audit and exact scope

Base commit 7de99705c68e08a5cabe43e5f73bcab33d678dc2. `scene/resources/material.cpp:948–949` declares albedo color with source_color; :1009 metallic data uses hint_default_white without source_color and :1015–1038 roughness/ORM data have roughness hints. :1671–1717 samples independently and multiplies by material values. `editor/import/resource_importer_texture.cpp:438–449` ordinary mip generation then optional normal-derived roughness mip generation; no joint material moment filtering here.

`servers/rendering/renderer_rd/shaders/scene_forward_lights_inc.glsl:19–29,57–59,83–88,252–295`: native F0=mix(.16*specular²,albedo,metallic), alpha=r², isotropic GGX D and Hammon V_GGX, direct f90=clamp(16.5*sum(F0),metallic,1), direct term multiplied by multiscatter compensation. r=0 disables direct specular in this source, so fixture r>=.06 and no zero roughness claims. `scene_forward_clustered.glsl:2377–2392`: environmental f90=clamp(50*F0.g,metallic,1), DFG A/B, weight=(1+F0*(1/B−1))*((f90−F0)*A+F0*B); :3193–3201 postmultiplies diffuse by albedo*(1−metallic). `scene_forward_clustered_inc.glsl:524–531` DFG sampling/compensation. These formulas are emulated numerically, not actual engine runs; half arithmetic saturation, full shader features, actual GPU interpolation and actual roughness-dependent sky/probe filtering not reproduced.

The exact common-lobe algebra requires one normal, one roughness, shared light directions/visibility and shared light-dependent terms across footprint, no clearcoat, F82, anisotropy, varying AO, decals, geometry or incompatible specular occlusion (native specular occlusion depends on metallic at clustered :2301–2305). Lambert direct diffuse, constant unit environment reflection radiance + fixed .25 diffuse irradiance in fixture. For general GI/SSR/IBL, same-roughness shared radiance must be valid; distinct roughness needs separately filtered radiance at each roughness. This is a material/pixel-footprint model, not a proof for arbitrary geometric view-dependent masking or flat averaging of procedural textures.

## Mathematics

Let E denote the same positive normalized footprint weights as mip sampling, F0 vector, m metallic, C linear albedo, K=1/B−1, t=(1−LdotH)^5, Df=E[(1−m)C], M1=E[F0], M2=E[F0²] componentwise. For common roughness/normal and f90=1 at every contributing texel, averaging the Godot coefficient after expansion yields:

- Direct Fresnel × compensation: (1−t)*M1+t+K*((1−t)*M2+t*M1)
- Environment DFG × compensation: A+(B−A)*M1+K*(A*M1+(B−A)*M2)
- Lambert diffuse uses Df rather than E[C]*(1−E[m]).

These moments are linearly mip-filterable, whereas their products are not. General varying f90 can be represented by additional E[f90] and E[F0*f90], separately for direct/environment (their native formulas differ), but arbitrary textures cost more channels. Three RGB moment vectors in f90=1 general case cost nine scalar channels, potentially three RGB(A) textures rather than ordinary color+metal mask; avoid this overhead unless visual testing warrants it. Verify guard at author/import time (common roughness/normal and f90), and never interpolate across a rejected footprint as if guard were valid. Constant material bypass is preferable to introducing quantization.

### Authored binary palette: compact option

Two constant known material classes with one mask p: E[g]=(1−p)*g0+p*g1 for *any* class constant g. Thus derive Df, M1, M2, direct/environment E[f90] and E[F0*f90] from the **same one linear mask**, with zero added texture channels if mask already exists. This removes f90=1 restriction for known classes, including dark materials. General exact formulas:

- Direct: (1−t)*M1+t*E[f90d]+K*((1−t)*M2+t*E[F0*f90d]).
- Environment: A*E[f90e]+(B−A)*M1+K*(A*E[F0*f90e]+(B−A)*M2).

Both use one GGX/DFG evaluation for common roughness. For distinct constant roughness, evaluate two independent material lobes and weight outgoing radiance by p; needs two D/G, DFG and environment radiance samples when roughness differs. This is an areal mix, not a stack of layered BRDFs. Author must supply binary class assignment, fixed class material parameters and common normal; this is not automatically valid for arbitrary texture blends. Special-purpose shader/asset helper possible; exact engine-standard IBL likely requires a renderer hook. No engine changes here.

## Reproduction

Run each from this directory:
```sh
node weighted_fixture.mjs > weighted-rerun.json
node mask_fixture.mjs > mask-rerun.json
node binary_fixture.mjs > binary-rerun.json
```
Each file contains the exact V8-tested function body wrapped for Node and checks SHA256 of the public synthetic source table `../native-dfg-compact/dfg-rne-128x129.rg16f` (66048 bytes Git blob 37a455ad77716a7745709502123db0aeb12e52a3, SHA256 6bfa6b24e8df2ec66c57effcd3550f4754bcdd6be0a470f09a52192b61067769; first 65536-byte aligned SHA256 2a4295d0a511e9bf5f734d9c1d7d56a07def1b7493e9406e1712e5b0a7e5a9a1). No dependency beyond Node. Exact V8 results in `results.json`. Metric is max RGB absolute error /(1+max reference channel); can exceed 1 for severely wrong predicted radiance. All references evaluate weighted native-model coefficients before filtering, not baked reference images.

## Findings

Weighted test: eight families ×256 footprints ×32 weighted samples =2,048 footprints. Guard accepts 1,024 fixed-normal/roughness f90=1 footprints, rejects 1,024 variable roughness/normal/dark-f90 footprints; full precision accepted max normalized error 2.52e-15. Guarded fallback identical to ordinary for rejected. Quantized RG16F moments no worsening >.001 among eligible, max absolute normalized .0003671. Constant material control already exact, quantized moments can introduce tiny error: bypass. Examples:

| Family | Mean direct ordinary→moments | Mean environment ordinary→moments |
|---|---:|---:|
| Binary metal | .034328→6.31e-17 | .074677→5.55e-17 |
| Mixed metallic | .007063→7.88e-17 | .014389→6.98e-17 |
| Varying color/spec | .007216→9.53e-17 | .015425→7.30e-17 |

Critical negative: unguarded dark f90 direct error .0971604→.5231763, +.4260159; varying normals worst increase +.32931; mixed roughness/normal +.15007. Thus don't apply common-lobe moments blindly.

Initial mask fixture: 4 binary patterns ×512 random UV/fractional LOD tests =2048, expands mip interpolation to independent base-texel weights. Final binary test: 4 patterns ×3 material modes ×256 random UV/LOD=3072, independent full base-texel weight expansion with max mask agreement 3.83e-14; dark f90 minimum .1782, equal roughness and distinct roughness classes. RG16F mask represents all 32² dyadic coverages exactly in this test; not guaranteed for larger textures. R8 mip coverage rounded independently at each level, not recursive quantization; zero worsening >.001 vs ordinary across3072 direct/env, worst absolute normalized .002672. Exact values:

| Mode | Mean direct ordinary→binary | Mean env ordinary→binary |
|---|---:|---:|
| Equal rough bright | .01989191→5.36e-17 | .08457052→3.12e-16 |
| Equal rough dark | .000087675→2.30e-18 | .000165601→7.90e-18 |
| Distinct rough two-lobe | .01896981→5.27e-17 | .09161011→2.36e-16 |

Distinct roughness single-lobe averaged roughness negative control worsens direct >.001 in 839/1024; mean .03909646 vs ordinary .01896981. Separate lobes matter. Linear albedo palette values must be obtained by converting authored sRGB once. Mask is **linear data**, not source_color; wrong sRGB mask decode gave max coverage error .2841395, bright environment mean .097398 vs ordinary .084571 and dark environment mean .0020403 vs ordinary .0001656. Proper per-mip sRGB encoding then per-texel decoding approximately works, but unnecessary; ordinary linear R8 or R16F recommended. Wrong encoded-space albedo mip averaging also failed many cases. This is analytic emulation of import choices, not actual PNG/VRAM import tests, and no use of a lossy block-compressed mask is justified.

## HOLD / next gate

Seek real authored binary-painted-metal asset with common normal, lighting and known classes. Build opt-in helper, default ordinary. Compare actual Godot linear-mask imported texture mip levels, sRGB negative, hardware trilinear, anisotropic footprints, moving minification, common roughness direct and environment, separate roughness sky samples, full default parity and performance. Binary class rasterization may need correct subtexel coverage from the source. Verify all material-specific nonlinear operations by guard, never modify engine defaults to fit this model. No real engine, GPU, game assets, PC or performance claims in this study. Research-only branch; no engine code.
