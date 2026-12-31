# Actual mapped microglints: bounded distribution vs conditional radiance cache

**Decision:** HOLD compact empirical clusters as a general normal-map
replacement. Strongest practical measured quality candidate here is actual
fixed-direction pre-shaded radiance filtering, especially a conditional
subtexel quadrature refinement. It is a **restricted, optional authored
planar-material quality specialist**; not a general glint renderer, no
engine/default/PC/GPU changes, no actual speed claim.

Main bf6c9467a24c384a09d6a12cf8eea650d17ce5eb, ledger
184867dbd58008d5f5c85144749bffd0cbe3bf1d, FAILED_RESULTS
c7d37281d2a4489cb4f1eae6caff17fdd07e90d5, SWARM_BOARD
166528b06d233a172ccf77c65566c048a87c9843, Cloud board
26846e25cb660817a0c97ec50171b00b88bd2875 /
8e893943355f27f1f5bf3eff9774ba147cc3e65f checked. No claimed/source changes.
Prior compact angular glint range index treated **discrete finite mirror light
disk and exact nearest texel visibility**, not continuously interpolated rough
GGX tails or prefiltered radiance. Prior joint position-normal GMM lost
raw speed/quality and increased storage; crossed fibers/BTF/affine geometric
GGX-AA and binary direct mixtures differ from actual mapped continuous microstructure.
No restatement of those as new.

## Public literature and native source

- [Yan et al., Rendering Glints on High-Resolution Normal-Mapped Specular
  Surfaces (2014)](https://rgl.epfl.ch/publications/Yan2014Rendering)
  considers actual position-normal distribution, geometry of the footprint and
  tiny glints missed by generic sampling. Their [paper](https://rgl.s3.eu-central-1.amazonaws.com/media/papers/Yan2014Rendering.pdf)
  uses triangular interpolation of normal projected coordinates (optionally
  upsampled) and analytic Gaussian integration. We do not implement their
  full method nor claim to outperform it.
- [Olano and Baker, LEAN Mapping (2010)](https://userpages.cs.umbc.edu/olano/papers/lean/)
  linearly filters first and second slope moments; original BRDF uses modified
  Ward/Beckmann, not our GGX. Our two strong moment-comparator integrations
  use exact sampled footprint moments and actual GGX response of fitted
  Gaussian slopes, not the published native shader. Importance128 avoids
  ordinary quadrature missing sharp GGX peaks.
- [Chermain et al., Real-Time Geometric Glint AA with Normal Map Filtering](https://xavierchermain.github.io/publications/glint-anti-aliasing)
  treats glinty multi-lobe BRDF slope distributions and normal filtering;
  explicitly acknowledges curved geometry causing changing half-slope over
  footprint. No claim this replaces it. [Tokuyoshi/Kaplanyan geometric
  specular AA](https://www.jcgt.org/published/0010/02/02/) and existing native
  projected derivative filter remain strong ordinary controls.
- Actual [Forward+ source](https://github.com/kasherdata/Mathdot/blob/bf6c9467a24c384a09d6a12cf8eea650d17ce5eb/servers/rendering/renderer_rd/shaders/forward_clustered/scene_forward_clustered.glsl#L1505-L1510)
  blob5eaa1e84add761eba8764fe8f1e913d3b71d8512 decodes normal_map.xy from
  texture and reconstructs Z from sqrt(max(0,1−XY²)); lines1738–1746 native
  derivative roughness limiter amount .25, cap .18. Actual
  [light shader](https://github.com/kasherdata/Mathdot/blob/bf6c9467a24c384a09d6a12cf8eea650d17ce5eb/servers/rendering/renderer_rd/shaders/scene_forward_lights_inc.glsl)
  blob249de218a977bc1e133ed1afed364803cd175cb7 isotropic D_GGX and Hammon G,
  Schlick F. Here actual source normal maps linear in XY, actual continuous
  bilinear field then reconstructed Z. Native-like baseline uses accurate
  sampled footprint mean XY, renormalized, source-style nearby-normal derivative;
  stronger than coarse approximate mip in some domains but not actual native
  trilinear hardware or exact derivative quad. Additional Toksvig-like
  mean-normal length variance broadening. No whole engine render claim.
- Previous source audit shows literal native orthographic view still
  −normalize(vertex_interp) in one Forward+ path. This is mathematical
  fixed V (Z axis) over a planar texture, not a native constant-V promise.

## Actual authored source maps and finite reference

512×512 **actual quantized RG8 normal maps**, procedural original texture
values reproducibly authored by code, no real or downloaded materials.
Gold flake case continuous base normals with rare spatially coherent angular
islands; broad hammered/random case adversarial; explicit nearest flake
control. Decode RG8 in linear space, bilinearly interpolate XY between
texel centers, reconstruct positive Z and normalize. Actual direct source
microfacet evaluation per sample: isotropic GGX D, Hammon G, metallic
constant F0, fixed orthographic V, directional L per frame, roughness² α=.012
(gold) or .018 broad. No fake new normals, no light transport, shadows,
actual 3D surfaces or varying direction inside pixel. Color only direct
specular linear HDR (no diffuse or ambient), hence appropriately dark
ordinary means on rare flake source. Real microgeometry is normal-mapped
planar carrier, not physical separate flake facets.

192×144 actual image; periodic authored map, axis-aligned moving texture
footprint width24 source texels/pixel (large minification), broad control
width16. Motion shifts by .43/.31 source texels/frame; L changes independently.
Reference dense actual normal-map ray samples as above, 8×8 subtexel sample
grid, exact weighted box of piecewise constant sampled radiance using periodic
summed-area tables, i.e. 36,864 source sample cells/24px footprint, not
an actual full native render or exact continuous integral. Independently
sample 96 actual moving footprints at *double reference subtexel density*
(384×384 actual normal-map queries for width24), tone RMS .000980/.001260,
worst1% .003345/.003547 main. Broad .000636. Reference finite but well below
large baseline differences. Explicit nearest reference exact within ideal
weighted box/numeric precision at S2 because source normal cells axis-aligned
and piecewise constant; independent point grid at arbitrary phase still has
small source-boundary discretization error. 
HDR linearly averaged before c/(1+c); sRGB only for display. RMS and worst1%
tone-space; temporal difference of candidate-reference residual at corresponding
screen pixel positions for two actual moving frames. No actual TAA/psychophysics.
Source normal texel pattern visual repeats because underlying map periodic,
not a claim to remove repetition.

## 1. Positive empirical clusters and conservative continuous bounds

For each 8×8 source tile, source field partitioned into 4×4 subcells per texel,
aligned to .5-centered texel interpolation boundaries, so each subcell lies
inside one bilinear XY map piece. Within a subcell, actual XY lies in convex
hull of its four corners. Center-to-corner vector distance maximum Δ bounds
all source XY deviation; rmax bounds XY norm. For normal z=√(1−|xy|²)
the normalized XYZ chart has derivative norm ≤1/√(1−rmax²), hence actual
unit normal Euclidean deviation ≤Δ/√(1−rmax²), angular deviation
≤2 asin(chord/2). Form tile-local positive representative clusters with
farthest angular seeds (preserve isolated modes), four kmeans assignment
iterations, exact count and mean representative. Group radius envelopes
all continuous subcell support, **not merely centers**. Only original
decoded source map known; source sampling or strict fallback for unknown
map/view/dynamic shading.

Actual compact packed metadata: each representative XY F16+F16, radius
F16 rounded up with source deviation/slack, U16 exact sample count, total
8B/node. 4/8 nodes per tile, 131,072/262,144 B additional to original raw
RG8 normal map 524,288 B. Nominal BC5 source 262,144 B (not actual BC
compression tested), overhead50%/100% respectively. Intermediate Python
arrays larger, no runtime GPU packing claim.

For fixed H,L,V, use positive cone angle intervals on dot(N,H/L/V).
GGX D monotone in nonnegative NdotH. Source Hammon product
G·NdotL=.5/[2(1−α)NdotV+α(1+NdotV/NdotL)], bounds with independent
positive dot intervals; reject cones crossing nonfront regions. Constant
Schlick F and light, exact cluster weights yield linear radiance bounds.
Guard full tile only if every channel of interval width≤.005 HDR
(conservative fixed tolerance). Quantized cone center decode plus upward
radius bound empirically tested; no outward hardware rounding guarantee.
Fragment footprint partial boundaries require actual source data. 

Main rare bilinear 4/8 nodes accepted800/844 of4096 tiles frame0 and734/785
frame1. Guarded output error about1e−6 against finite dense reference,
because **all failed tiles and partial boundaries use expensive dense actual
source oracle**. That is a validity witness, NOT an implemented fast algorithm.
Logical dense work only ~8–9% reduced vs 36,864 per pixel. Unguarded8
spatial RMS .00816/.01287 but requires true dense boundary shading,
not equal cost to raw64. Actual per-frame fixed-direction shared cache
sees every source texel in both x/y boundary union because many repeated
UV patches traverse periodic source: independently verified axis coverage1.0
both frames. Therefore every source sample is touched somewhere at boundaries;
dense fixed-light pre-shade has fewer redundant source visits than this
tile fallback scheme, plus no metadata. 
Broad bilinear guard accepted **zero** of4096 tiles, unguarded4/8 .0640/.0568
versus strong Toksvig .01322 and LEAN importance .01342, so refuse.
Explicit nearest main accepted1858/2012 tiles; interval tests pass but
actual straightforward cached source response at 1 shade/source texel
already exact (roundoff) in this fixed-L workload. HOLD general.

No observed accepted sampled-bound violation across original/control results
(with numerical comparison slack). F64 computation against sampled reference,
not formal GPU certification. [Main images](images/kind1-bilinear-w24-frame1.jpg),
[first results](first-bilinear-results.json), [broad/nearest controls](guard-control-results.json),
[fixed-direction boundary coverage](boundary-cache-check.json).
 
## 2. Actual residual sampling, subtile occupancy (no dense oracle)

Share four representative/radius records from an 8×8 source tile but store
exact counts per 2×2 subtiles (4×4 source each). Four U16 counts per cluster,
additional131,072B; total262,144B, same nominal BC5 source payload. Counts
sum to actual source subdivision weight; absent rare mode in a subtile no
longer forces that subtile to refuse. Same continuous support cone, same
.005 HDR interval threshold. Actual known fully covered accepted subtiles
weighted exactly over footprint. Residual sample points accepted from
deterministic 2D Sobol sequence conditioned on not landing in accepted
subtiles; exact residual geometric area multiplies actual mean. Not unbiased
proof for fixed Sobol sequence, no guessed residual data. Raw actual rays
evaluated only selected positions; no dense fallback. 
Main rare actual accepted subtiles 8638/6982 of16384, covered36.65%/29.66%
footprint area. Zero observed interval violations vs finite dense tile means.
Two policies:
- actual conditional64 raw rays (same raw count as ordinary64) **plus cached
  representative response/metadata assumption**: RMS .03517/.04554 vs
  ordinary Sobol64 .04320/.05280; gain18.6%/13.7%, temporal .05217 vs.06052.
  Uncached group work36 additional shade evals/pixel (logical total100),
  not same total uncached work.
- strict64 logical shades including metadata group evals: reserves36,
  leaves28 actual residual rays. RMS .05395/.06790, temporal .07427:
  **worse** than ordinary64. Extra metadata/branch overhead not even included.
Conditional clustering improves quality with cache reuse but far from dense
reference; no speed default or broad replacement. 
[Actual conditional images](images/sub-kind1-bilinear-w24-frame1.jpg),
[results](subtile-results.json). Stronger fixed-direction cache proved better.

## 3. Strong conventional winner: pre-shade actual source radiance

With fixed view/direction/material on the declared plane, source radiance
can be evaluated once per source texel/subcell for that lighting pose, then
filtered as **linear reflected radiance** (not averaging normals or inventing
normal distribution). Actual raster sample response evaluated per source
subcell at S1/2/4, periodic SAT exact weighted box. A real implementation
could use prefiltered radiance texture and native mip hierarchy, whose
approximate footprint filtering must be measured. CPU SAT is oracle, not
proposed live renderer. Any change to view/light/material/source/UV chart
that affects shading invalidates cache; moving footprint alone does not.
Strong same-assumption comparison to cached cluster path:

| main rare bilinear quality | frame0 RMS | frame1 RMS | temporal RMS | actual source shades/pose or query work |
|---|---:|---:|---:|---:|
| ideal normal mean + native limiter | .044431 | .064742 | .028633 | ordinary filter |
| Toksvig-like | .041595 | .060649 | .027775 | ordinary closure |
| LEAN-like importance128 | .044344 | .064178 | .028264 | actual 128 weighted response evals/pixel |
| direct regular64 rays | .040099 | .053951 | .059056 | 1,769,472 per image |
| source cache1 | .074763 | .075436 | .025043 | 262,144 |
| source cache2 | .007400 | .015397 | .009187 | 1,048,576 |
| source cache4 | .003688 | .004737 | .005340 | 4,194,304 |

Native mean/roughness removes gold rare glints; ordinary random samples are
noisy; pre-shading 1× misses true between-texel glints and can be worse.
Subtexel 2× cache is strikingly better at lower **logical shade count** than
raw64 (excluding SAT/filter/memory), 4× better still. Not claimed native
performance. Broad control: ordinary native-shaped mean mistakenly creates
huge smooth bright lobe (RMS .56085), strong Toksvig .01322, LEAN importance
.01342, source cache2 .01085, cache4 .00346; no blanket statement that
roughness/moments always fail. Nearest control cache1 actual exact roundoff,
no need extra distribution. See [main native-like/cache image](images/cache-kind1-bilinear-w24-frame1.jpg),
[cache metrics](cache-results.json), [control metrics](cache-control-results.json).

## 4. Practical conditional radiance quadrature

Improve the actual cache2 at fixed output cache density and same extra shade
budget: U=2 subgrid, each base source subcell center radiance evaluated once.
Use actual continuously bounded source support cone as above, rank by
full direct BRDF upper-minus-lower radiance interval. Fixed **top20%**
source subcells (209,716/1,048,576) get additional four actual direct normal-map
samples inside subcell and replace center by average; others ordinary.
Compare random20 same extra actual rays and storage and uniform cache3/4.
Cache stored radiance remains same 2× resolution; approximate partial
subcell footprint mean can smear rare peak near boundary, no guarantee
general. Exact dense source reference used only to score. No fitted
normal-map texel values or missing source details.

| main | frame0 RMS | frame1 RMS | temporal RMS | actual shade evaluations |
|---|---:|---:|---:|---:|
| uniform cache2 | .007400 | .015397 | .009187 | 1,048,576 |
| random20 cache2 | .006615 | .012988 | .007776 | 1,887,440 |
| **ranked20 cache2** | **.003710** | **.004763** | **.005381** | **1,887,440** |
| uniform cache3 | .014332 | .009107 | .012278 | 2,359,296 |
| uniform cache4 | .003688 | .004737 | .005340 | 4,194,304 |

Matched extra shade/work, ranked dominates random. Near uniform4 quality
and temporal with **55% fewer logical actual shade evaluations** and
4× smaller calculated RGB16F cache output (6 MiB vs24 MiB, before mips).
Support radius F16 would be additional2 MiB (not actually quantized for
this adaptive path; actual support F32 grid4 MiB). Both original map and
cache retained; overhead direction-specific response build, support lookup,
risk evaluation/reduction/sorting and mip generation not measured. No GPU
speed claim. At broad control ranked .007764 improves uniform2 .010852
and random20 .009732, but uniform3 .006507 and uniform4 .003461 superior
at higher work/storage; preserve adverse data. Rare-flake candidate most
promising. [Actual adaptive sheet](images/adaptive-cache-kind1-w24-frame1.jpg),
[results](adaptive-cache-results.json), [broad control](adaptive-control-results.json).

A **cheap chord rank** ranking-only approximation uses known center normal
chord q=||N−H|| and precomputed angular support chord radius r, so true
chord lies in [max(0,q−r),min(√2,q+r)] for the positive H region.
Use NdotH=1−chord²/2 to rank GGX D interval width. This avoids dynamic
acos/cos on L,V,H and full G bound, not a full specular bound/certificate.
Main rare picks 99.873%/99.877% same top20% as full risk, actual RMS and
temporal indistinguishable. Broad control picks85.15% and **regresses**
.016651 vs ordinary2 .010852/full risk .007764. Cheap rank only for
explicit rare-flake qualified material and actual A/B, otherwise full risk
or uniform cache. [Cheap rank results](cheap-rank-results.json).
 
## Engine next step and limitations

Strong practical route for *fixed tangent-space view/directional light or
sufficiently stable authored material*, not arbitrary moving viewpoint.
Use actual shading compute of source texture at 2×, optional conditional
refinement near real normal-glint support, generate radiance mips/anisotropic
filter before high-quality material response. Cache key must include actual
L,V, roughness, texture revision, shading color and any dependent visibility;
rebuild/invalidate when changed (no stale invented highlights). This test
rebuilds on both distinct directional light poses. Arbitrary curved armor,
varying half-vector/point lights/normal map blending, shadows, parallax,
overlapping lighting, reflections, or unknown material require general
validated distribution renderer or direct supersampling. No unproved
reuse across angular direction, geometric perspective or changing shading.
Potential cache at asset/bake stage for stable lighting; live view-dependent
direct response is more limited. 
Native hardware acceptance later with owner authorization: render actual
same authored RG8 source with active native mip/normal compression and
native limiter/TAA/anisotropy, exact high-resolution native subdivisions,
ordinary fixed-direction cache2/4 and ranked candidate. Actual subpixel
motion, linear HDR resolve, glint peaks/tails, view/light direction change,
clip/mask boundaries, broad and nearest controls, careful native
normal decoding, actual FP16 radiance/support format, derivative/UV footprint.
Measure complete compute/mip/update/lookup cost and VRAM on both Vulkan and
D3D12. No code changes or native hardware execution in this archive.
All reference images actual CPU rendered normal-map ray fields, measured
numerically; source shape and logical bytes/work stated separately.
