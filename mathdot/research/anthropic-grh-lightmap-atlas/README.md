# GRH source-body transfer: finite lightmap atlas packing and certificates

**Research only.** Simple area branch pruning is exactly conservative for the existing texel-count objective; additional proof-inspired packing bounds add little. HOLD elaborate bounds; optional quality-oriented atlas packing merits native benchmark only when large bakes benefit. No engine code, PC, visual render or measured performance, no default changes.

## Source body receipts (not proof validation)

Source repository lsernau/grh-lean, immutable commit 72fead102f663d5c7a407964a13dc0cf9d977207. Selected actual Lean bodies inspected textually under `grh-compact/src/Lib/`:
* `Adelic/QuotientMeasure/Packing.lean` blob 498aaa596eb8176d0ee865c61f94e8391a478f7a L97–143. `integral_rpow_neg_le_of_layers`, `encard_le_of_separated` and `tsum_le_of_separated`: volume/count estimate by disjoint balls and growing containing ball; integrate a layer-count bound. Finite analogue is disjoint padded rectangles and capacity counts, not the analytic infinite series or GRH result.
* `Adelic/Reduction/MinkowskiSecond.lean` cc0f8a639dfe23caf2ca91b348a09628e60f814e L27–50: quotient count integral and Minkowski-first multiplicity proof via measure-preserving unfolding. Analogy: counting occupied area and finite slice/grid capacity; not an algorithm for rectangle placement.
* `Adelic/Reduction/FirstMinimum.lean` 701ad5475dc3fe1156447ce513009f9a57be6525 L24–91: lattice minimum and norm/comparison, positive minimum. No 2D atlas transfer.
* `GLn/SchurModule/Gram.lean` 8fe5056636a40d11e2d287f94fbd8ae2cfc03c57 L30–155: symmetric polynomial kernel and Gram/adjoint identities. No direct packing transfer.
* `DiscreteSeries/CuspKernel/BesselSchurBound.lean` b952a0f44ada9a6691c1a98b8fe0ba1544615d26 L42–138: invariant integral and normalized convolution energy identity under exact special group-kernel assumptions; no generic filter/atlas transfer.

No token `sorry|axiom|unsafe|admit` found in these five actual file texts; imports/theory not audited, Lean not executed, no assertion GRH or the selected proof is formally valid. They are established packing techniques re-expressed independently for a finite problem.

## Actual Mathdot baseline

Pinned Mathdot main 80acbce3de5f80060be41e9946275293a84d410a.
* `modules/lightmapper_rd/lightmapper_rd.cpp` 273eca2587840f7d4a862fd6baa5f39d783bb142 L306–402: ceil-power-of-two minimum square from largest padded mesh, pad by max(2, denoiser range) times supersampling factor, enforce texture/device limit. Candidate dimensions alternate square → horizontal 2:1 → square; repeatedly partial pack remaining meshes per slice. L387–393 selects strict lower total width*height*slices (ties keep earlier candidate); offsets centered with existing (1,1,0) L375. L405–430 creates albedo/emission layers and copies placement. L466–467 normalizes by atlas dimensions.
* `core/math/geometry_2d.cpp` 06f55cb6f04d2be7873a6d61adaf3dafa3f43a5d L398–428 calls STB partial pack with exactly atlas width nodes; returns by original mesh ID.
* `thirdparty/misc/stb_rect_pack.h` 6a633ce666a8600d7d974996fea072faabe939b3 L269 default skyline, L343–385 bottom-left search, L388–437 available best-fit alternate, L445–495 skyline update and L524–534 height descending then width descending comparator; L552 sorts. Independent grid model derives same bottom-left placement, not running STB. Earliest minimum height occurs at a left skyline transition: shift left within a constant run cannot increase covering maximum. For best fit also test right transition alignment; same goal and ordering, but not a claim bit-exact to native implementation; native allocation/tie/large-coordinate behavior untested. Equal-size ties change identities, not modeled count. Model supports no rotations, same padded integer rectangles, power-of-two atlas dimensions, repeated layers as baseline.

## Exact conservative capacities

Given positive integer padded rectangle widths w_i heights h_i, atlas W,H and s layers, total area A=sum_i w_i h_i <= s W H. Thus lower count ceil(A/(WH)); if lower count*W*H >= incumbent total, this candidate cannot beat existing strict improvement. Use checked wide exact integer sums/products in native, do not propagate modeled JS integers beyond safe range.

At any horizontal line inside a layer, rectangles with w_i > W/(k+1) cannot be more than k, so integrate y to bound sum of their heights <= kH s. Transposed argument for tall rectangles. Also strict widths > W/(k+1) and heights > H/(l+1) ensure every qualifying rectangle contains an interior point of k-by-l equally-spaced grid (coordinates i W/(k+1), j H/(l+1)); interiors disjoint, each grid point belongs to at most one. Count <= kl s. Strict inequalities necessary at equal spacing; boundary contact permitted. Maximum of these and area bounds gives conservative lower bound. This is ordinary discrete counting, not a new theorem. We test k,l up to 8 and model no fractional padding.

Pruning can reduce expensive repeated pack attempts in offline bake. It cannot improve texture image quality itself. Retain exact incumbent dimensions/placement and strict tie behavior; initial baseline first valid, no candidate skipped if no incumbent. Current native output objective is texel count not actual VRAM or timer. If layer count/device or additional native constraints matter, include them as feasibility checks; no invalid candidate admitted.

## Experiment

`node witness.js` runs original JS integer geometry and independent exhaustive controls. 216 synthetic layouts (36 each similar/random/thin/mixed/largewide/alternating; 12–90 meshes, padded by 2,6,10, max atlas512). 1152 baseline dimension candidates under native dimension sequence. Every packing is explicitly checked for bounds, pairwise nonoverlap, progress, mesh IDs. All multi-layer pack orders tested use original, unrotated padded shapes.

Ordinary alternatives: skyline BF (native library option), adding portrait 1:2, expanded power-of-two shape family max aspect 4:1 with each dimension independently covering padded largest, and MaxRects best-short-side-fit with height/width, area and long-side sort variants. For MaxRects, every inserted rectangle splits all intersecting free rectangles and redundant contained free regions are removed. Only change incumbent on strict lower area/slices; retain existing layout if tied. Expanded shapes are a separate option from native shape sequence, not automatically allowed by all pipeline/hardware constraints.

| model | total allocated texels | improvement vs BL | cases strictly smaller |
|---|---:|---:|---:|
| source-like BL native dims | 32,657,408 | — | — |
| try source-like BF too | 32,542,720 | 0.351% | 4/216 |
| portrait BL added | 32,559,104 | 0.301% | 4/216 |
| bounded expanded shape BL | 32,133,120 | 1.605% | 17/216 |
| MaxRects multi-sort, native dims | 30,978,048 | 5.142% | 66/216 |
| combined expanded shape BL and MaxRects | 30,674,944 | 6.070% | 76/216 |

Combined maximum per-layout modeled saving 33.33%, weighted packing fraction 75.39%→80.26%, zero larger outputs by selection. Not visual fidelity or measured frame speed. Source total padded area 24,619,403. All source-like candidates validated lower bounds, 124/1152 strict stronger than area. Area-only skip578/1152; adding strip and grid bounds skip583 (only five additional), exact same baseline aggregate outcome and ties modeled by strict comparison. Combined candidate exact lower-bound objective reached in 72/216 within native dimensions for MaxRects stage. Native-like full baseline performs 5549 slice packs; MaxRects stage adds 11520 slice packs plus expanded shape work, potentially substantial CPU cost; skip counts are not wall clock. BF requires 5580 additional layer pack calls. Expanded-shape loop tested 2128 dimension candidates, skipped1498 based on shared conservative lower bound and incumbents, 3934 additional BL packs. MaxRects added there can be slower still.

Independent exact exhaustive bitmask placement on 300 tiny 3–5 texel integer bins (up to six meshes, tests all lower slice counts), zero bound violations. Area bound tight244/300, added bound264/300; strict better20/300. This confirms corner/count logic and reveals modest benefit rather than implying scalable exact packing.

## Handoff / recommendation

* **First** actual project lightmap bake profile: collect authorized, anonymized padded dimensions and current bake time/array layer count/actual allocated bytes; compare untouched source baseline at live branch. Area-only early-out is simple and could reduce setup work if packing matters. Strip/grid calculation costs more for only 5 additional skips here; HOLD. Checked arithmetic required.
* Try separate opt-in MaxRects quality mode for large bake memory, first same native candidate dimensions; bounded quality search, keep source layout if no smaller valid result. Verify same padding and no rotation, same mesh IDs, offsets/mip/dilation/downsample/denoiser range and UV placement; actual output physically equivalent up to expected stochastic sampling differences. Do not assume better visual quality: changed placement can affect filtration, precision, seams and stochastic sampling. Check valid power-of-two dimensions, max device size, actual array layer limits, memory format, no oversized or empty rect surprises, and preserve cancellation/progress. Expanded portrait/4:1 dimensions lower priority until actual shader, import/export, texture arrays, non-square mip and hardware constraints validated.
* A/B on same real scenes and bake settings: source padded content and texture/blit bounds, native placement checks and no overlap incl padding, seam fidelity and indirect lighting under representative scenes, timing (packing CPU and total bake), actual bytes/mips/SH layers, array limits, and runtime sampling performance. Same resolution per mesh; no root cause claimed for FPS. If gains modest or bakes rare, leave native default. No general proof-derived renderer feature recommended.
