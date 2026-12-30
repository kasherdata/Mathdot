# Compact conditional authored weave (research / no engine changes)

Follow-up to [authored-weave-halfvector-transport](../authored-weave-halfvector-transport/) at ca653ac8f3226ba51aae88e4a9f0c9ea1378a528; this review branch starts from that prior research commit, not a renderer edit. The reference is the same authored periodic opaque height envelope of crimped warp/weft yarns, anisotropic GGX single scattering + diffuse + Charlie-like fuzz and actual heightfield ray visibility. It is not a measured fabric, fiber volume, transmission/multiple scattering or arbitrary recovered texture. Existing Godot anisotropic GGX and authored normal maps remain appropriate for many assets (flat native control exact). No PC, hardware timing, or proprietary code.

Public primary methods: [Rusinkiewicz half/difference coordinates 1998](https://www.cs.princeton.edu/~smr/papers/brdf_change_of_variables/), [Lawrence/Rusinkiewicz factored BRDF / NMF research](https://gfx.cs.princeton.edu/proj/appear/), [Irawan/Marschner measured procedural woven cloth](https://www.cs.cornell.edu/~srm/publications/TOG12-cloth.html), [Cornell micron-resolution fabrics](https://www.cs.cornell.edu/projects/ctcloth/). Neither half-angle parameterization nor NMF itself is novel; the specific normalized yarn masking/Smith residual, valid-domain warp and budgeted grid combination are the attempted transfer.

## Math
Reference local anisotropic GGX specular projected-cosine cancellation as in previous branch:
```
 L_spec(V,L) = F(V·H)/(4 N·V) * Σ_j area_j D_j(H) V_j(V)V_j(L) G_j(V,L)
 Dbar(H) = Σ_j area_j D_j(H)
 B(H,D) = Σ_j area_j D_j(H) V_j(V)V_j(L) G_j / Dbar(H)
 L_spec = F(V·H) Dbar(H) B(H,D)/(4 N·V).
```
Here V_j visibility includes local positive angular support, G=2/(a(V)+a(L)) with each a≥1, and D is the half-vector difference orientation (not NDF). Dbar ≥0 and B∈[0,1] for positive weighted samples; if Dbar=0 refuse or return zero spec. Store rapidly varying NDF mass separately at 2° half elevation ×4° azimuth; compress only the bounded residual, while actual half-vector moves. If approximant Bhat clamped to [0,1], pre-Fresnel product absolute error ≤ |Dbarhat−Dbar|+Dbar|Bhat−B|. This does not certify continuous azimuthal interpolation, geometry changes or finite float.

Use masked positive W(H)·U(D) rank2/4/8 on B with nonnegative weighted least-square objective (ordinary multiplicative updates). Signed masked SVD comparison clipped to physical residual range; independent positive or signed RGB diffuse/fuzz factor, stored as BRDF and multiplied by macro N·L. Positive packed basis preserves nonnegativity under convex interpolation, signed requires clamp. Swapping V/L leaves H and difference azimuth modulo π unchanged; reciprocity of ideal sampled BRDF representation up to numeric rounding after dividing outgoing radiance by N·L. Full energy conservation not proven; sampled controls below. Training visibility uses same interpolated positive sampled direction factors as archived table, exact local nz signs additionally enforced; held-out reference uses fresh marched rays (not fitting held-out light pairs).

### Physical difference angle warp
Standard half-angle rectangular grids include impossible angles, especially grazing. With a=cosθ_H, b=sinθ_H·|cosφ_D|, minimum macro Vz,Lz = a cosθ_D−b sinθ_D. Let ρ=sqrt(a²+b²), ψ=atan2(b,a), then this equals ρ cos(θ_D+ψ). For minimum ν>0, Hθ≤acosν and
```
 θ_D,max=acos(ν/ρ)−ψ ≥0,
 u=θ_D/θ_D,max ∈[0,1].
```
Choose ν=.12; sample uniformly in u, not θ_D. Every grid corner in its own H,φ_D frame now represents physical V/L; prior invalid-corner fill/renormalization no longer necessary. Test all 54,432 grid nodes valid for silk. Guard query if θ_H outside range, max angle vanishes/unstable, u out of range or configured nongrazing threshold; use broad threshold .25 where accuracy established. Use robust frame near H pole and wrap both azimuths. Warp removes geometric validity holes, **not** guarantee of approximation accuracy for all physical directions. Curved or grazing as previous branch, no extrapolation.

### Author-selected direct grid
Because a compact direct RGBA table can be faster than factorized arithmetic, also store B + 3 rest BRDF components at a coarse warped H/D grid, independently dense 2D Dbar. Search fixed integer subsampling steps under byte budget against *only* the fine authored training table (physical radiance weights for spec and rest separately, not held-out geometry). Bilinearly expand positive tables, choose lowest objective, test on fresh geometry heldout. No arbitrary per-frame optimization. Dense normalized table is strong larger-memory tier. This is preferable to the old direct table of total spec, which has to resolve the sharp NDF and Fresnel together.

## Results (actual CPU reproduction)
All comparisons use prior 64² spatial yarn samples and 128 held-out light/view pairs. Smaller table allocations are equal-ish total bytes for full RGB response, not equal GPU performance. Old half table scalar spec alone is 114,912 B plus RGB rest cache, old Gram ~153KB/384 terms (rank8) or ~544KB/1536 terms (rank16), again plus rest. New R16F coefficient estimates include 2° Dbar map 8,280 bytes; no runtime texture layout overhead, metadata or masks counted.

Unwarped common nongrazing corner-valid subset 62/128:
| material | weighted rank4 (21,912 bytes, 16 terms total) | equal-size direct (24,408B) | old scalar half + rest | old Gram + rest | same geometry normals no shadows |
|---|---:|---:|---:|---:|---:|
| silk | 6.29% | 17.67% | 13.01% | 2.89% | 24.14% |
| linen | 3.82% | 16.06% | 3.69% | 1.32% | 6.14% |
| velvet | 4.07% | 20.38% | 6.25% | 0.98% | 3.66% |
These are total radiance L2, not per-pixel max or photographic realism. Silk rank4 worst relative per-query 29.28%; old Gram 10.94%. **Narrow** worst >100% even nongrazing, Dbar interpolation max23.39%, reject; flat normal/native macro exact, rank4 adds error, bypass. Velvet where normal-only already good may not warrant added cost.

Warped common nongrazing subset 63/128, physical domain guard 107/128 vs unwarped corner guard76/128:
| material | signed rank4 21,336B | positive weighted rank4 21,336B | direct 24,408B | dense direct 443,736B | old Gram |
|---|---:|---:|---:|---:|---:|
| silk | 5.69% | 7.15% | 8.07% | 3.78% | 2.94% |
| velvet | 2.83% | 3.47% | 4.54% | 2.57% | .98% |
| linen | 3.10% | 3.31% | 4.49% | 2.82% | 1.32% |
Warped narrow still fails, signed4 12.94% L2 worst per-query 141.28%; do not select. See result logs for full rank2/4/8, signed/positive, and grazing results. Raw unguarded interpolation was very poor in old unwarped atlas. Warp broadens valid region but e.g. signed4 silk still 10.80% L2 across all physical warp-eligible 107; do not confuse geometry guard with error certificate.

### Actual moving-light and smooth fallback (silk)
Adaptive training-only 24,576-byte budget chose 24,408 bytes (steps 3,3,2,2 of fine grid). 16,384 chose 16,344; 36,864 chose31,320; 65,536 chose54,360. 
Two 180-sample moving azimuth sweeps at θ_v=θ_l=55°, φ_v=0/45:
| candidate | absolute total L2 (two sweeps) | adjacent-frame difference error L2 |
|---|---:|---:|
| old Gram | 3.88%, 2.06% | 24.21%, 24.39% |
| signed rank4 | 7.89%, 5.58% | 18.50%, 21.27% |
| adaptive 24,408-byte direct | 5.95%, 5.55% | 27.91%, 25.64% |
Lower temporal difference error does not mean lower absolute error; direct and factor trade off. 
Optional smooth old-Gram fallback: w=smoothstep(.18,.34,min(Vz,Lz)), forced 0 outside warp valid domain. On 128 heldout, 52 compact only,20 both,56 Gram only. Signed4 hybrid full L2 8.96% vs old Gram8.56%; adaptive direct hybrid9.49%; weighted positive rank4 hybrid9.20%. Worst relative signed-hybrid29.35%. Old Gram expensive stage is needed for 59.375% of queries; potential term count ~922 instead of1536 in this distribution (not actual speed; reference evaluators deliberately evaluate all candidates, GPU would route). Both θ55 sweeps compact-only, so all expensive terms could be skipped. Keeping fallback Gram resident **does not save its memory**; compact-only tier saves memory but needs another accepted fallback. Alpha blending inside validity band avoids hard threshold; only these finite tests, dense directional seam tests still needed. Sampled hemispheric integration at θv0/60/80 (256 Sobol directions) yielded hybrid RGB max .239 vs reference max .253, no full hemisphere proof.

## Practical GPU choice, not performance claim
For direct coarse 4-D RGBA table, store Htheta×Hphi textures per (u,φD) array layer. Four hardware-bilinear layer reads and manual bilinear difference interpolation, one Dbar 2D read, one dmax evaluation (or tiny 2D LUT, with guarded mapping), and analytic Fresnel/cosine. Rank4 uses two basis reads for spec, four for RGB rest, one Dbar plus 16 dot terms; more fetches than vectorized direct in this plausible layout. Rank2 only8 dot terms, rank8 32. Thus the direct table may be better practical latency than low-rank even when slightly bigger, and dense direct 443KB could be a high-quality memory-rich option. No actual device benchmarks, samples, register/occupancy or texture-cache claims. Zero default effect. 
Use authored periodic pitch/orientation; near field must resolve actual yarn phase/geometry. Prior exact periodic phase-marginal theorem gives an aligned footprint acceptance bound: with field mean + 1D marginals + interaction, error of uniform tile average controlled by fractional-period remainders and phase correction; add current approximation error, don't apply to arbitrary oblique or mismatched texture footprints. Near detailed garment/curved folds, narrow glitter, arbitrary normal maps/asymmetric geometry and non-periodic material fail this scope. Need continuous seam/half-pole tests, actual fur/silk/linen/velvet garments against explicit fiber-based reference, hardware LOD and multiple lights, actual memory/timing and user taste before implementation. 
## Reproduction
Branch includes prior reference source in sibling folder. Python 3 NumPy/SciPy/Pillow, run `OPENBLAS_NUM_THREADS=1 python compact.py silk linen velvet narrow flat`, `python warp.py silk velvet linen narrow`, `python adaptive.py silk` (other materials accepted by argument, not automatically validated). Logs captured in per-batch files. No actual engine source patched. HOLD deployment; candidate authored specialist and clear performance/memory trade-off for Claude PC evaluation.
