# Dynamic-direction microglint source cache: sparse current-radiance rebuild

**Review / optional authored specialist; no native runtime integration yet.** CPU measured from actual encoded and interpolated 512² RG8 XY normal maps, real bilinear mapped GGX/Hammon specular shades, 192×144 moving UV footprints, independent moving directional light AND eye directions. No inferred absent normals, no proprietary code, no hardware timing. Based on the already published [conditional normal-map microglints](https://github.com/kasherdata/Mathdot/tree/review/conditional-normalmap-microglints/mathdot/research/conditional-normalmap-microglints) study d349077d; its public references Yan et al. 2014 (position-normal distributions), Olano/Baker 2010 (LEAN), Chermain 2021 and Tokuyoshi 2021 remain the mathematical context. This result is not a claim of novelty for pre-shading or bounding-volume hierarchies. Main/ledger/failed/swarm pinned bf6c9467/184867db/c7d37281/166528b0; Cloud coordination 3880be6c/90baed4f. No engine, shared files or PC changed.

## Why refreshing is necessary

Flake peaks are narrow. The source is truly bilinear interpolated XY plus reconstructed Z, as in the preceding source comparison. Directional light L and view V are common across a flat authored patch. Slow changes each frame use L(z=1,x=.14+.006t,y=.075+.002t), V(z=1,x=.002t,y=-.003t), fast L x=.14+.060t,y=.075-.018t and V x=-.018t,y=.030t; all normalized. Thus both half direction and Fresnel/visibility genuinely move. Alpha=.012 rare coherent gold flakes; alpha=.018 broad adverse hammered map. True periodic footprint width24/16 source texels. Finite 8× source reference evaluates 16,777,216 actual normals each pose, exact positive-area integration of sampled field. Reference is finite, not a continuum or native physical renderer; previous study checked 8× against 16× on selected queries, not these new moving angles. All display RMS is Reinhard-toned linear RGB; tail is worst 1%; temporal RMS is change in signed toned residual. Dynamic half cache fields stored actual binary16 RGB then decoded float32. Source identity/material/normal/sampler revision must be exact; changing these invalidates metadata and cache.

## Measured results: dynamic stale cache, expensive current-cone guard

After pose0, average of four actual poses:
| case | slow RMS | fast RMS | slow temporal | fast temporal |
|---|---:|---:|---:|---:|
| full adaptive rank20 rebuild | .004186 | .003484 | .0013274 | .0065354 |
| .003 HDR current/old guard | .004211 | .003488 | .0013274 | .0065322 |
| stale pose0 | .017469 | .027974 | .0073985 | .0198982 |
| future-key angular linear interpolation, 4-step interval | .007882 | .013832 | .0044372 | .0177593 |
| actual stochastic scrambled Sobol64 raw rays/pixel | .045940 | .030876 | .0505501 | .0458920 |

Future-key interpolation is a generous noncausal conventional control (two 6 MiB endpoint fields, known future angles, no interpolation error in key endpoints); actual key construction inside script repeats only to compute the comparator. It is not a recommended dynamic algorithm. Stale field visibly fails. In exact source-cone guard, keep old decoded stored RGB only if its maximum <=e AND a conservative current all-source-radiance upper <=e. Both in [0,e], so no cumulative drift from arbitrary earlier pose. Ideal proof, finite binary16/float comparisons only. No measured guard violations for thresholds .001/.003/.005. At .003 slow refreshes 9.66–10.29% of subcells (523,141 modeled shade evaluations mean vs full1,887,440), fast 11.14–54.63% (999,826). **The script computes the full current rank20 field for verification**; these are counterfactual logical update work counts, not reduced actual computation or speed. All-source per-cell angular bounds, sorting, reading old data and rebuilding mips can overwhelm benefit. Half rounding at strict boundary requires explicit headroom or outward arithmetic in implementation. This path is secondary.

## Stronger actual sparse stateless result

Build immutable offline normal cones over B×B subcells of a 1024² output field. Each center XY rounded to F16 then decode and reconstruct Z; radius increased for decoded center discrepancy and rounded upward to F16. Each cone contains all continuous piecewise-bilinear normal values by prior subcell angular support proof and chord triangle inequality. Actual packed metadata 6 bytes/block, B=2 1,572,864B; B=4 393,216B. No previous light, no future angles, no global rank/sort. Each frame:
1. Compute H=normalize(L+V). For cone unit center C, chord radius r enclosing all actual normals, lower bound c=max(0,||C-H||−r). If C·H−r, C·L−r, C·V−r are not >.05 refuse skip. For positive cos angle, squared sine >= c²(1−c²/4), monotonic to sqrt2. Exact isotropic GGX D upper = a²/[π (a²+(1−a²)c²(1−c²/4))²]. For Hammon G times cosine, G*NdotL <= .25/[(1−a)(C·V−r)]. F <=1. Multiply by same ENERGY=.045. This is an ideal real-arithmetic conservative bound, not outward FP32.
2. If upper HDR <=.003, output zero block. Otherwise actually evaluate four subtexel bilinear mapped GGX shades for each cell and store mean in RGB16F. No stale cache state and no ranking. In CPU fixture, dense comparator independently evaluates all cells to detect any wrongly omitted stored HDR value. All field writes, metadata reads and downstream filtering still cost.
3. Filter linear radiance footprint (not averaged normals); CPU uses exact positive periodic area of the piecewise-constant cache. Native actual texel/mip/geometric anisotropic sampler compatibility is a later gate. At partial subcells, collapsed cache4 differs slightly from high-density original cache4, so report both.

Actual rare moving 5 poses:
| method | average tone RMS | adjacent temporal RMS | avg actual source shades | output RGB16F bytes |
|---|---:|---:|---:|---:|
| uniform4 | .0035293 | .0065419 | 4,194,304 | 25,165,824 |
| uniform4 collapsed to 2 | .0035293 | .0065355 | 4,194,304 | 6,291,456 |
| sparse B2 | .0035555 | .0065326 | 1,733,971 | 6,291,456 |
| sparse B4 | .0035489 | .0065330 | 2,599,130 | 6,291,456 |

B2 saves **58.7% actual shaded samples** vs strong uniform4, with +0.74% mean tone error, similar temporal residual. Shade counts per pose 651792,876032,1452240,2376272,3313520 (−84.5%,−79.1%,−65.4%,−43.3%,−21.0%). B2 compared against uniform4 collapsed identical output density and exact support. B2/B4 no omitted finitary cell above .003+2e-6; max omitted decoded half in B2 .002306 across 5 poses. First pose static sparse output is slightly worse than full, preserved; later fast pose can be slightly better by coincidental bias, not a proof. Full uniform4 high-quality comparator still stronger on some cases. No old light glow. Actual direct64 after-shading ~1.77M per frame, similar avg shade count but much higher RMS. B2 still has 262,144 guard evaluations, whole output writes, 1.5 MiB metadata and mip costs. B4 cheaper guard but more shading; choose only using measured GPU profile, not theoretical sample counts. 4× output-density reduction is calculated RGB16F payload relative to full4, not actual hardware VRAM allocation/mips.

**Hard negative:** broad hammered normal map fast poses1/4 B2 omits only 1.28%/3.75%, actual shades 4.140M/4.037M, B4 effectively all. Extra guard likely loses standard rebuild. Refuse author category or a conservative measured reject/dispatch based on coarse workload fraction; no general normal map or lighting speedup. High angular change in rare pose4 itself much weaker. Known planar common L,V is essential. Curved/skinned character, per-point view/light, changing light positions, shadows, material factors, mixed geometry, arbitrary footprints and actual production sampling unvalidated. No claims that this is an original missing-texture recovery method, no generic BTF/PCA. Runtime candidate HOLD until full hardware cost including scan, clear/mips, cache sampling and resource residency; fixed-direction offline cinematic/authoring use remains promising.

## Reproduction

Python NumPy, SciPy, Pillow. Run from this directory; each JSON line is result or actual JPEG encoded (decode to inspect). Source copies study.py/adaptive_cache.py are original prior study, included for independent reproducibility. 
```
OPENBLAS_NUM_THREADS=1 python dynamic.py 1 slow 5
OPENBLAS_NUM_THREADS=1 python dynamic.py 1 fast 5
OPENBLAS_NUM_THREADS=1 python coarse_guard.py 1 fast
OPENBLAS_NUM_THREADS=1 python coarse_guard.py 2 fast
OPENBLAS_NUM_THREADS=1 python sparse_rebuild.py 1 fast
OPENBLAS_NUM_THREADS=1 python sparse_rebuild.py 2 fast 1 4
```
Last broad temporal comparison spans 3 frames, not adjacent; do not compare with rare adjacent temporal metric. CPU in-memory execution; actual measured shade counts are source invocations in sparse candidate, all GPU costs not measured. Exact source current tone images and raw JSON here. Slow row2/3 recovered by identical deterministic rerun without JPEG emissions; slow frame4 JPEG not retained. Future validation: isolated RD GPU compute with actual RG8 source bilinear and packed normals, fixed tangent V/L, every cache texel compare actual FP32/FP16 and per-pose counters; compare actual full4, collapsed4, direct64, sparse B2/B4, native normal mip/roughness and wide-angle/tangent/point-light/refusal. Render actual time strip with unchanged silhouettes and lighting. Test actual shader precision/format, source revision, mip/footprint edge, high-frequency normal data. Measure total dispatch+barriers+all mip work+draw+memory per GPU, not sample counts alone. Public native renderer requires explicit known material specialization; no generic engine change suggested.
