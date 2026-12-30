# Positive marginal-preserving static diffuse GI with bounded compressed multibounce tail

**Photoreal transport research: promising static-room conditional GI complement, HOLD runtime GPU integration.** Source Mathdot 80acbce3de5f80060be41e9946275293a84d410a. No main/engine/board/ledger/PC modifications. Objective: convincing full multi-bounce diffuse color bleed and indirect fill for dynamic lights in mainly static interiors, with adjustable quality and predictable error. Not whole photoreal rendering, arbitrary scene GI or replacement for dynamic glossy/specular path tracing.

![Synthetic furnished room: direct rays only, two diffuse bounces, dense multibounce reference, conservative compressed tail.](room-soft.svg)

CPU synthetic room render (858 patches, live per-pixel visibility-tested direct soft-light approximation using a 4×4 isotropic-point-light cluster and cool fill, identical per-surface bilinear interpolation of diffuse indirect patches and exposure). Compressed multibounce frame relative RGB L2 .01717% vs dense multibounce; two-bounce-only 12.619%. Direct shadows and indirect color bleeding visible. Agreement is against matched discrete diffuse transfer/interpolation, not a photograph, path-traced image or GPU. Additional coarse patch panel included.

## Native engine and prior art
- servers/rendering/renderer_rd/environment/gi.cpp blob 148958b7ae4c59a5b3f49b493f997fb69453bf3e: 339–350 voxel GI two-bounce toggle; 492–527 SDFGI SH history and octahedral probes. servers/rendering/renderer_rd/shaders/environment/sdfgi_direct_light.glsl blob 6806394e26470256e74eab85b879c5c78c57e9bf, 218–276: bounce feedback using albedo/probes with spatial/occlusion weights. servers/rendering/renderer_rd/shaders/scene_forward_gi_inc.glsl blob e15b16b5bc438073e5c9d9690469b4a75dd99a8e, 4–38 voxel cone trace, 131–203 SDFGI octahedral probes, trilinear/facing/occlusion. Existing GI has different dynamic/probe/volume tradeoffs, not a source bug/actual benchmark. scene/3d/lightmap_gi.cpp blob 7a4f4e4427e91fe84bb7bda37b6b2044e75281bb, 250–328 captured tetrahedral SH probes; 416–510 mesh/light/probe discovery, 1100+ bake. Native lightmaps appropriate for immutable lighting; this is dynamic source response on static known diffuse geometry, not baked static radiance. Integration needs separate diffuse irradiance atlas/receiver handling, no direct/GI double count.
- [Hanrahan, Salzman and Aupperle 1991 hierarchical radiosity](https://lightfield.stanford.edu/papers/rad/) established adaptive form factor hierarchy/error control and shooting/gathering. [Precomputed Illuminance Composition for real-time GI](https://jojendersie.de/wp-content/uploads/2013/06/picrgi_i3d16_author.pdf) combines hierarchy, surfel/direct updates and irradiance caches. [Silvennoinen et al. 2016 precomputed local reconstruction](https://arisilvennoinen.github.io/Projects/RTGI/index.html) supports dynamic lights/materials in mostly-static scenes. These are strong production-scale methods, not reproduced or timed here.
- [ReSTIR GI](https://research.nvidia.com/publication/2021-06_restir-gi-path-resampling-real-time-path-tracing), [ReSTIR PT/GRIS](https://research.nvidia.com/publication/2022-07_generalized-resampled-importance-sampling-foundations-restir), [Real-Time Neural Radiance Caching](https://tom94.net/data/publications/mueller21realtime/mueller21realtime.pdf) address dynamic multibounce rays/radiance, including glossy/specular in different algorithms. Appropriate alternatives/complements for dynamic geometry, not compared with invented hardware timings. Classical radiosity, low rank, SVD, positive matrices, CG and defect correction established. Contribution: **nonnegative reciprocal block approximation preserving each patch's row/column marginals and observed support, attach brightness-range/weighted-variance error bounds and use exact transfer for early high-frequency bounces or residual refinement**.

## Physical reference and matrix model
Opaque Lambertian static room and furniture, surface patches area a_i, spatially fixed RGB diffuse reflectivities 0≤rho_i<1. B_i radiosity (outgoing flux per area, radiance B_i/pi), E_i direct reflected irradiation + emissive surface term. Form factor F_ij is outgoing cosine-hemisphere probability from uniform area of patch i to j. Reciprocity K_ij = a_i F_ij = K_ji≥0. Row sum≤a_i for passive transfer.
 
For each RGB channel:
 
    B=E+A B; A=diag(rho_i/a_i) K.
    q=||A||_infinity=max rho_i sum_j F_ij <1.
    B=(I-A)^(-1) E = sum_{k>=0} A^k E.
 
Geometry channels shared; no spectral, glossy, anisotropic, transmission or arbitrary BRDF claim. 

Reference: two 6×4×3m interiors (furnished bench and pillar; alcove two narrow partition screens and bench), warm wall, blue wall, neutral ceiling, colored floor/furniture. 400/426 rectangular patches, 48/58 coarse groups. Each patch sampled uniformly in physical face area and cosine-weighted hemisphere using scrambled 4D Sobol, trace actual first-facing rectangle intersection. 32,768 rays/patch (27.07M first-hit geometry rays total), independent 8,192-ray bake. All rays hit. K raw estimate via counts; symmetrize (a_i Fhat_ij+a_j Fhat_ji)/2. Reciprocity noise may yield row>a_i; cap by symmetric factors s_i=min(1,a_i/row_sum), multiplying pairs s_i*s_j. Conservative not perfect continuous energy equality, removed only .0717%/.0698% mass at high sample count; max pre-cap rows1.00389/1.00453. Independent lower-sample bake changes full discrete solution mean RGB L2 .187%/.208%, worst .304%/.277%. QMC sampling/patch discretization/direct integration/interpolation separate from internal approximation certificate (which treats given K as finite exact reference). Closed scene geometry static.
20 light/source scenarios each: 16 moving warm+cool point-light scenes, broad ceiling and 3 localized emissive patch controls. Direct term actual segment visibility from uniformly sampled receiver patch positions, cosine and inverse-square distance. Render panels additionally per-pixel direct rays. 

## Compression preserving physical invariants
Partition by surface and spatial patch groups (4×4, or whole surface then recursive splits), symmetric off-diagonal K subblock X, exact diagonal and unsupported blocks. Let r_i=sum_j Xij, c_j=sum_i Xij, M=sum r_i>0. Approximate Y_ij=r_i c_j/M; zero-mass skip. Nonnegative and **exactly preserves every row and column marginal**. Opposite block Y^T, reciprocity preserved. Hence no row energy excess, uniform input transfer exactly preserved blockwise. Not pointwise correct visibility: extra guard refuses Y>0 wherever X observed zero (zero rows/cols can stay zero). Recursively split or exact sparse. Observed QMC zeros not certified geometric visibility, but no added links relative to finite reference, unlike unrestricted rank1 approximations. Score maximum half L1 residual per receiver area across both directions; choose compressed only if factors+metadata less than sparse nonzero values and score≤tol. Store two marginal vectors, mass, scalar residual ratios and group refs. Apply one weighted sum per direction then scale output. Dense assembled for validation only. Sparse/marginal factors can be batched; no measured throughput.

### Error certificates: range and weighted variance
For row r>0, R_i=X_i−Y_i sums to zero; subtract midpoint of source radiosity range:
 
    |R_i dot x| <= 0.5 ||R_i||_1 (max x-min x).
 
Store gamma_R=max_i 0.5||R_i||_1/r_i per direction; upper target error ≤gamma_R*r_i*range(x), with albedo/area factor to obtain A multiplication. Optional per-row L1 residual metadata tighter, higher memory.
 
Weighted variance extension even for rank>1: Q_j=c_j/M shared positive source marginal, D_ij=(Xij−Yij)/r_i with zero sum. Weighted Cauchy–Schwarz:
 
    |R_i dot x| <= r_i sqrt(sum_j D_ij²/Q_j) sqrt(Var_Q x).
 
For rank1 this is chi-square(P_i||Q). Store maximum per direction, two extra scalar metadata; compute weighted mean/variance with same marginals, use min(range, variance). Q=0 contributes zero by support. Can reduce pessimism for bright isolated patches, not always tighter; extra dot work. Quantization must preserve positivity/marginals or attach postpack repair/certificate (not actual GPU tested).

### Optional signed SVD residual modes
R=X−Y has zero row/column sums, nonzero singular vectors orthogonal to constants. Add σuv^T from residual with explicit zero-mean projection on active rows/columns and scaling 0≤beta≤1 so total Y+beta σuv^T remains nonnegative; unchanged zero-support and transpose symmetry. Preserves physical marginals. More arithmetic/precision complexity; tested rank2/3 improves errors modestly but sometimes worse work, not default. Strong comparator actual Frobenius-best rank1 SVD on same selected blocks, positive vectors; may violate original row energy, cap conservatively before comparison. Not complete published hierarchy.

### A posteriori full multi-bounce bound
For approximate Bhat, true residual r=E+A Bhat−Bhat. Approx residual plus block compression bound. By positivity:
 
    |B−Bhat| <= (I−A)^(-1)|r| <= [||r||_infinity/(1−q)] 1.
 
Tighter localized bound: group patches by fixed surface/region g, offline W^g=(I−A)^(-1) indicator(g), each channel. If per-group residual envelope max r_g, componentwise bound sum_g W^g r_g. Extra memory N×regions×3, can use coarser region labels/one all-ones response to trade accuracy. Fixed geometry and rho; recompute when changed. All finite reference tests below with actual error not asserted as continuous physical/GPU proof.

## Accuracy where most valuable: exact early bounces, compressed tail
Direct E sharply varies around shadow/emission, diffuse bounce fields often smoother. Keep exact k powers (k=1 or2), solve X=(I−Ahat)^(-1) A^k E, add E+...+A^(k−1)E. Compression residual applied only to smoother X, dramatically lower error. If exact early sourced from approximate live rays/probes, include early uncertainty in residual. This is adjustable many-bounce transport, not just stopping after two bounces. 
One exact full residual correction: r=E+A Bhat−Bhat, corrected Bhat+(I−Ahat)^(-1)r (classical defect correction), exact dense scan costs. Convergence if ||(I−Ahat)^−1|| ||A−Ahat||<1, not universal; check actual residual and positivity, fallback. 
K reciprocal => A similar to symmetric H=diag(sqrt(rho/a)) K diag(sqrt(rho/a)); I−H SPD since spectral radius≤q. Use CG in transformed space with previous frame warm start, zero-rho handled separately. Exact vs compressed compared. Adaptive runtime may select bounce counts/tolerance or refine responsible blocks, exact blocks must actually available; no simultaneous free memory saving.

## Results
compression.py: 20 cases per room ×5 tolerances; dense reference vs compressed rank1 all/early-bounce tail/one residual correction and SVD. All tested row/solution certificates zero violations; no new observed-zero links; max row drift1.67e−16; matrix-free action agrees assembled to4.45e−16. Mean RGB indirect relative L2 (B−E reference):
 
|Room |tol|stored values / symmetric sparse|factor visits / original nnz|all approximate|exact1+tail|exact2+tail|residual correction|
|---|---:|---:|---:|---:|---:|---:|---:|
|furnished|.0015|64.60%|58.88%|.4343%|.0611%|.0228%|.0023%|
|furnished|.012|51.15%|46.63%|1.8247%|.2741%|.1078%|.0352%|
|furnished|.04|47.57%|43.61%|3.0609%|.5356%|.2154%|.1104%|
|alcove|.0015|75.04%|69.46%|.3916%|.0578%|.0234%|.0021%|
|alcove|.012|62.00%|57.42%|2.0261%|.3368%|.1534%|.0418%|
|alcove|.04|58.94%|54.92%|3.5603%|.6197%|.2610%|.1436%|

At .012 exact2+tail 20/20 per room admit 2% maximum full-scene peak radiance per-component error certificate using surface-response + gamma range; max actual peak error .1108%/.1483%; max bound1.0046%/1.9912%. At .04, same certificate furnished20/20, alcove19/20, per-row L1 admits20/20; fallback remaining. All-approx certificates often too weak. SVD matched blocks .012 mean indirect errors2.773%/3.004% after row cap (uncapped max row1.01298/1.02572); .0015 .466/.399%. Not claim universal best-vs higher rank hierarchy/probes. Strong exact truncated one/two/four/eight bounce baseline furnished55.84/32.52/11.81/1.71% relative indirect error, alcove59.03/36.80/15.29/2.99%. Shows multibounce tail visible, not merely correction.

rank_variance.py: separate8192 QMC bake, 20 each. rank1 4×4 groups tol .012 exact1+tail, furnished mean .2623% indirect L2, visits49.57%; weighted variance+range region max1.6695% admits20/20 vs range2.2579% 19/20. Alcove .2810%,58.70% visits; bound1.7751% admits20/20 vs range2.3489% 19/20. Zero violations. Rank3 improves mean to .2135/.2421%, increases visits51.58/60.84%; whole-surface grouping sometimes cheaper but larger bounds. Don't always prefer added residual rank. Variance overhead not included earlier CG proxy.

cg_visual.py: independent16,384-ray bake each, 16 moving-light frames warm-start CG, numeric tolerance .02% scene peak. tol .012 two exact + compressed tail mean indirect L2 .09364%/.13732%; max actual scene peak .06221%/.14799%; max region cert .50144%/1.47292%, zero violation incl solver residual. Mean matvecs per RGB channel exact7.0625/8.375 vs compressed tail5.1042/6.4792. Counting early exact, factor visits, conservative range/region cert reductions/read proxy, cost67.63%/72.81% of exact sparse CG. NOT GPU/CPU timing; actual data access and factor overhead; direct light update same excluded.

fine.py: 1,432 patches 8,192 rays/patch (11.73M rays), denser furnished discretization, 5 source cases. Sparse original1,087,396 directed nonzero. Whole surface hierarchy visits41.03%, scalar stored43.57% (0.947MB vs2.175MB symmetric sparse values-only FP32), mean indirect .08443%, max .11014%, max region peak cert1.1137%, no violations. Coarse 4×4 groups visits42.11%, storage44.99%, mean .05987%, max cert .9883%. No continuous discretization convergence claim.

negative.py: bench shift .12/.45/1m re-evaluate direct light/reference while using stale transfer: true indirect errors1.70/5.23/10.07%, darkest20% patches local mean normalized error3.0/12.5/32.7%. Must invalidate or update geometry, not assume localized error bound. Removing support guard tol .04 creates9,590 new observed-zero links, .645 area-weighted mass; visits improve .468→.302 but mean physical support violated and mean L2 slightly worse. Preserve observed zeros necessary, not complete continuous visibility proof.

soft_visual.py: 858 patches, 17 actual per-pixel shadow rays/point samples, 300×214 panel, ideal same interpolation within planar surfaces. Compressed frame linear RGB L2 .017169% vs dense, max absolute radiance .000623; 2 bounce12.619%. Images no actual game/photographic reference. 

## Handoff for realtime photoreal interiors
1. Single static furnished room or level, actual geometry + diffuse albedo + patch/texel metadata. Precompute cosine first-hit form factors using correct BVH/scene geometry, independent ray reference; prototype uses dense all-pairs finite matrix allocation offline (27M first-hit rays for two rooms, not game-scale bake speed). Real large scene must use spatial hierarchy/sparse precomputation, not assume dense allocation scales. Preserve physical area reciprocity, support and row sum after packing.
2. Compute actual direct surfel/patch lighting with shadowing, keep strong near/visibility-boundary interactions exact. Prototype factorized block reductions with sparse transport + symmetric iterative solve, diffuse irradiance atlas only, use correct albedo conversion and avoid double direct/GI. Static diffuse base may complement current ray/probe GI or transient residual correction. Exact early bounces/corrections require actual full operator or equivalent accurate live rays: **if retain exact operator alongside compressed, memory not saved overall**. Stream or refine if feasible; otherwise static all-compressed tier vs exact tail tier separately. Default off, fallback on bound/scene invalidity.
3. Budget: 1,432 patch fine case dense FP32~8.20MB, symmetric sparse values2.175MB, factors+gamma~.947MB, but IDs/group offsets/mass headers and W region response extra (~.309MB if18 surfaces×1432×3 float). Naive per-factor or sparse row indices4 bytes may nearly double values; shared group IDs/contiguous indices improve; measure. Exact early operator adds storage. 400-patch furnished .012 factors~.0965MB versus sparse values .189MB, W21,600 floats .0864MB. Current iterative proxy 16 frames ~21.39M coeff+cert visits vs31.63M full sparse CG, ~1.34M/frame (400 patches), at160fps nominal~214M visits/s with loads/computation not GPU timing. Direct light update, atlas updates and renderer work excluded. User quality setting optional; real AMD GPU timing required.
4. A/B actual stylized RPG and photoreal scene with strong colored light bleed, shadows, many objects, actual normal/roughness/stylized materials, compare SDFGI/baked and high-quality dynamic ray reference. Actual nonlinear lighting/postprocessing, receiver map seams, IBL and specular remain separate. Static cache invalid if furniture, doors, characters affect transport; use live GI or residual correction, not stale cert. No claim diffuse cache alone yields photoreal engine.
5. Real dynamic path transport (ReSTIR GI/PT, radiance caching) and specular/directional reconstruction needed for full photorealism. This positive static diffuse representation can serve as deterministic low-variance base; dynamic residual research separate. No PC, engine, main, ledger or scene changes.

Rerun Python NumPy/SciPy/Pillow scripts, OPENBLAS_NUM_THREADS=1 recommended. Synthetic images/logs only.
