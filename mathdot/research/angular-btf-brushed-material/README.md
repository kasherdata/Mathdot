# Angular reflectance capture for original brushed bronze
**HOLD the BTF representation as a general quality or equal-residency gain.** A standard log-PCA angular representation improves same-resolution low-res appearance against ordinary anisotropic PBR; a half-vector parameterization helps glint-focused heldout states. But conventional higher-resolution normal/roughness PBR wins at a smaller payload and better overall motion, and the actual closeups preserve coherent fine brushing that the 64² BTF blurs. No native GPU/engine evaluation. Applies only to explicitly authored direct-light static material captures in the evaluated UV domain; not a universal spatial texture codec, BRDF replacement, or missing-detail recovery. Original virtual brushed ridges and sparse shallow scratches, not a measured metal specimen.

![Heldout CPU direction images](results/comparison.jpg)

## Reproduce
```sh
c++ -O3 -std=c++17 -fPIC -shared tracer.cpp -o tracer.so
OPENBLAS_NUM_THREADS=2 python experiment.py
OPENBLAS_NUM_THREADS=2 python equal_budget.py
```
NumPy, Pillow. Source first 847b55636ddde95c2a5e09aaf4f35fee46dbd426; pilot diagonal shared-edge issue (7 missing rays at one view) fixed by 1e-12 barycentric boundary allowance before rerun 2fa713168e46f2ff5acbd4cd95aa8c6a24ee9c9b. All valid capture samples then hit the bounded mesh interior by assertion. No continuum or exact watertight proof. Strong final presentation 43adfabf6ce4aaa55de8dc2f7267f028c724bdae, equal-budget independent control effd257a22951d0172341819a9d416730874b085. Actual 384² grid (294,912 triangles), ordinary isotropic microfacet metallic BRDF on geometry with direct directional self-shadow, no ambient/exposure/indirect. Captures originate at specified base UV points along view rays, not screenshot reprojection. Reference is actual independently traced virtual detail, not real-world measurement.

Primary literature: [NeuMIP](https://dl.acm.org/doi/pdf/10.1145/3450626.3459795) (BTF representation, clustered PCA, multi-resolution reflectance); [Real-Time Neural Appearance Models](https://research.nvidia.com/publication/2023-05_real-time-neural-appearance-models) (shading coordinates and microfacet priors); [Filtering After Shading](https://research.nvidia.com/publication/2024-05_filtering-after-shading-stochastic-texture-filtering) (separately shaded sample reference). No claim of novel PCA/half-coordinate method.

## Actual captures and representations
Ordinary direction grid = three elevation × eight azimuth each for view/light, 576 angle pairs. Alternative = same 24 view directions × 6×4 half-vector slope nodes, 576, of which 516 have light above surface and 60 intentionally invalid. 64² four separately shaded subpixels per direction. Ordinary primary rays 9,437,184, half 8,454,144 valid-direction rays; shadows hit 102,735 and 252,387 respectively. Capture wall CPU ~28.6 sec each, not GPU. 
All models fit training only. Standard PCA uses symmetric Gram eigenbasis (exact sample-side SVD algebra), rank12 raw and log1p(8L) variants. Alternative evaluates grid coordinates from half vector; explicit invalid corner/unsupported angular fallback to conventional anisotropic PBR, not extrapolation. Rank9 additive residual sits on the strongest calibrated anisotropic map. Actual in-memory float16 coefficient/mean/basis arrays, not a theoretical compression rate. No persisted learned weights; code regenerates them. 
Payload per 64² representation, before mips/header/alignment: pure rank12 PCA/logPCA 333,312 bytes + mandatory shared conventional fallback maps 73,728 =407,040. Rank9 residual 256,128 +73,728=329,856. Full FP16 table 14,155,776 +73,728. Ordinary 64² analytic nine-channel FP16 maps 73,728. Stronger 128² maps 294,912 bytes (27.5% smaller than total rank12 incl fallback); four native-shaped subtexels shaded then box-averaged per original 64² pixel, stronger quality than normal filtering before shading and more shading work than standard one-fetch runtime. At 256px visual comparison, normal maps are sampled at actual 256², BTF at 64² and bilinear upsampled; high spatial quality is deliberately an unconstrained baseline, not equal storage.

### 58 independent heldout angles (display-space RMS, tone then sRGB)
| Method | All | Glint18 | Grazing16 | General24 | Mean within-path motion residual |
|---|---:|---:|---:|---:|---:|
| 64² isotropic normal PBR | .16596 | .2091 | .2135 | .1019 | .07554 |
| 64² calibrated anisotropic PBR | .14178 | .1855 | .1890 | .0776 | .0632 |
| Ordinary pure PCA | .1158 | .1295 | .1283 | .0971 | .0835 |
| Ordinary log-PCA | .1060 | .1284 | .1257 | .0760 | .0724 |
| Ordinary residual | .1433 | .1700 | .1865 | .0944 | .1063 |
| Ordinary full table | .0941 | .1171 | .0926 | .0778 | .0734 |
| Half-vector pure PCA | .1103 | .1357 | .1308 | .0776 | .0684 |
| Half-vector log-PCA | .0993 | .1174 | .1115 | .0776 | .0657 |
| Half-vector residual | .1271 | .1591 | .1654 | .0776 | .0832 |
| Half-vector full table | .0966 | .1085 | .1117 | .0776 | .0658 |
| **128² matched-budget PBR, shade then filter** | **.08698** | .13793 | **.10790** | **.03482** | **.03809** |

Ordinary angular grid admitted 48/58 and half only 25/58 (12/18 glint,13/16 grazing,0/24 general). Values include fallback; same-resolution half-log's 6.3% RMS improvement over ordinary log is not a broad generalization claim. Against strongest equal-budget PBR it is worse overall (~14.2% larger RMS and ~72.5% larger motion error), though glint subgroup improves ~14.9% RMS at higher storage; even then glint motion .0410 vs .03592 is worse. Strong full angular table still loses aggregate against equal-budget PBR. Fitted analytic gain .4 at 64² and 4 on 128² training subset, no heldout fitting. Linear and p99 metrics, individual queries, admissions and high-resolution sample receipts in JSON. High-res actual analytic normal PBR display error .1623/.0772/.1173 in three selected views compared with ordinary log-PCA's .2142/.1744/.2154 and half-log .2254/.1885/.2429. Real grain preservation visible first and last columns. 
No reciprocity/energy conservation, arbitrary resampling/mip, global illumination, multi-light, rotation, strong neural BTF or real target GPU cost measured. Actual per-pixel decoding would require compressed spatial coefficient texture fetches, runtime dot-product plus stored angular interpolation (16 corner coefficient vectors at each query, possible coherent per-object/light precompute), log exp plus unsupported angle PBR fallback; pure basis storage can be packed into shader textures but not implemented/compiled. At rank12, mean+36 vector coefficients for RGB (13 RGB values per spatial texel, 39 scalars), not comparable to one native normal sample without profiling. 
Conclusion: spend extra texture budget on resolution first. Half-vector log interpolation may still be a close authored glint-specialist research direction if very low spatial-frequency or layered scattering defeats ordinary PBR and higher-resolution strong baseline; require actual measured licensed BTF, angular/reflection peak and spatial sampling sufficient, mips/perceptual temporal/reciprocity/energy guards, material-specific native benchmarks and fallback. Existing layered normal/roughness pathways remain unchanged. No PC, main or engine files edited.
