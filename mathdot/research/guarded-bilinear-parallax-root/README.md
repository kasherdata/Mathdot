# Guarded local bilinear parallax first-root reconstruction (CPU research)
 
Primary background: Fábio Policarpo, Manuel Oliveira, João Comba, *Real-Time Relief Mapping on Arbitrary Polygonal Surfaces*, 2005, https://www.inf.ufrgs.br/~comba/papers/2005/tog-2005.pdf ; William Donnelly, *Per-Pixel Displacement Mapping with Distance Functions*, GPU Gems 2, https://http.download.nvidia.com/developer/GPU_Gems_2/GPU_Gems2_ch08.pdf . These motivate per-pixel height-field intersections; this research does not copy their algorithms or provide a new novelty claim. It tests a short-ray conditional simplification using the local bilinear interpolation structure, rather than arbitrary-ray distance volumes or hierarchy.

Actual Mathdot renderer anchor: revision 30650db7d75973e7a5699fe4f3e887f8f8cc5d78, [scene/resources/material.cpp](https://github.com/kasherdata/Mathdot/blob/30650db7d75973e7a5699fe4f3e887f8f8cc5d78/scene/resources/material.cpp#L1533), blob 36b9f8800e24eb5a8f5454c19b8f9591f261c207. Lines ~703–725 force linear height filtering (and preserve mip/aniso choice where requested); ~1533–1579 generate the actual deep parallax ray UV=baseUV−view_dir.xy*heightmap_scale*.01*t, adaptive layer count mix(max_layers,min_layers,abs(view_dir.z)), sequential samples until current depth exceeds effective sampled depth, then one linear intersection interpolation. ~4055–4056 default layer counts 8 and32. The test emulates this scalar fixed-base-LOD version (including fractional layer count and previous sample fetch), not the actual GPU textureGrad/implicit LOD, floating loop semantics or a shipping renderer benchmark.

## Restricted geometry and mathematical guard

Assume immutable 2D height texture, periodic repeat, known **base-level linear filtering** (no trilinear/aniso, compression/driver precision assumptions, dynamic material, perspective-varying ray or arbitrary height geometry). Use effective depth ∈[0,1] after normal/inverted flag. In normalized texel interpolation coordinates x=N*UV−0.5, each ray parameter segment contained in one bilinear interpolation cell has affine local x(t),y(t). A bilinear height h(x,y)=a+b x+c y+d xy is therefore a quadratic along the ray. The crossing function F(t)=h(uv(t))−t is quadratic on that cell. Need earliest nonpositive point, not any root.

Cheap O(1) refusal: the full ray from t=0 to1 traverses at most 1+|floor(x_end)−floor(x_start)|+|floor(y_end)−floor(y_start)| cells (conservative count, includes simultaneous crossings as two). If upper count>4, use original POM. Compute only bounded cell intervals for accepted count, partition at texel-center grid boundaries. Reject uncertain near-coincident distinct crossings (test 1e-10 in t); exact coincident crossings may share one breakpoint. Native numeric partition/range proof remains mandatory for real shader.

Within a cell use three samples of crossing F at endpoints and middle; the next interval reuses the previous end sample. Reconstruct P(s)=A s²+B s+C, s normalized across that interval, C=f0, A=2(f1+f0−2fm), B=f1−f0−A. This is exact for ideal bilinear arithmetic. At nodes s=0,1/2,1, the sum of absolute Lagrange basis weights is ≤1.25 (e.g. for 0≤s≤1/2 the only negative basis is 2s²−s, giving 1+2s−4s²≤1.25, other half symmetric). Given a certified absolute sample uncertainty ε, true F lies within P±δ where δ=1.25ε plus conservative coefficient/evaluation allowance. No observed device ε is available yet; cannot certify actual hardware interpolation from this CPU model alone.

**Monotone reference candidate**: use derivative endpoints to certify true F derivative ≤−μ (if sample uncertainty ε, derivative error ≤8ε/interval duration from derivatives of the three Lagrange basis functions). Skip only definitely positive cells, accept unique bracket and robust quadratic solve. This refuses nonmonotonic cells. Study also a more general, preferred enclosure:

- Start with P(0)>δ, other states refuse (do not assume initial root).
- Compute exact quadratic minimum on interval endpoints and interior vertex if convex. If min(P)>δ, true F positive throughout; safely skip. If −δ≤min(P)≤δ, uncertainty includes a possible shallow/tangent crossing; refuse to legacy.
- If min(P)<−δ, solve each shifted quadratic for the **first** crossing P=+δ and P=−δ on this interval. Because the start is definitely positive, the earlier root of each shifted quadratic bounds the actual first hit: no F≤0 before first P≤δ and F≤0 is guaranteed at first P≤−δ. Earlier intervals already certified positive. No global monotonicity requirement; handles well-conditioned double crossings.
- Robust root formula with C'=C−target, D=B²−4AC': for B<0 use 2C'/(-B+sqrt(D)), avoiding subtraction cancellation; otherwise a valid first crossing with positive start needs A<0, use (-B−sqrt(D))/(2A). Validate finite, range, order and polynomial residual. Use midpoint of root enclosure, error ≤ full width/2. Accept only if half width≤0.0005 normalized depth. Otherwise fallback.
- No partial path or silent root fabrication. Include attempted candidate fetches in cost of refusals. The method neither changes actual geometry nor renders self-shadows.

Test uses ε=0 or known emulated binary fractional rounding of bilinear outputs to nearest 1/4096, ε≤1/8192; δ adds 1e-12 and enclosure test 1e-10 binary64 slack. The latter is not actual native GPU error. For real material one must confirm exact source effective depth conventions, sampler wrap/filter/LOD, interpolation weights, UV precision, stable cell boundaries, near-degenerate discriminants, and conservative error budgets; no arbitrary mip or anisotropic sampler eligibility.

## Original held-out experiment

16 table groups: 64,128,256,512² periodic source textures × flat, smooth sinusoidal, sharp groove, random noise. 400 independent rays per group = 6,400, each with random orientation/cosine and normalized shift scale .005 to .05. Test exact ideal depth samples and independently rounded output samples. Compare native-source POM emulations (8/32 default, and stronger 16/64 layers) against independent reference constructing each visited cell polynomial directly from its four authored corner heights and solving first root by derivative-partitioned bisection, not the candidate's three-sample quadratic. Actual binary64 comparison with 1e-10 slack, no GPU/interval proof. Two variants max2/max4 cells; four-cell enclosure gives best aggregate conditional sample count with tested distribution.

- Exact four-cell enclosure 2,800/6,400 accepted; known rounding model 2,795 accepted, 0 observed root-bound violations. Quantized accepted mean root error .0000588125 vs default POM .0002336567 (74.8% smaller); max .000251901. Accepted candidate uses avg 4.645 filtered samples vs legacy 11.179; all rays incl failed attempts and fallback 8.439 vs 11.288 (25.2% fewer filtered accesses). Loop/branch/sqrt ALU and hardware coherence excluded; sample counts are not GPU timings. Near-normal short rays can save accesses; large/high-res rays quickly fall back.
- By texture resolution, quantized four-cell enclosure accepts 1,453/1,600, 861/1,600, 355/1,600, 126/1,600, respective mean hybrid reads 5.321 / 8.187 / 9.939 / 10.309 vs legacy 11.925 / 11.599 / 11.053 / 10.576. High-resolution aggregate savings small. Higher-range rays are not a viable unconditional use.
- Whole-image aggregate normalized depth error modestly improves (quantized .00276045 vs default .00283681; stronger 16/64 POM still .00121269). Some smooth quantized cases lose slight accuracy vs a lucky ordinary interpolation; no pointwise no-worsening guarantee. This is a cost/quality subset method, not a high-fidelity replacement for all deep parallax.
- Adversarial narrow double crossing in one bilinear cell: true first root .199844819; source default proxy returns .891381628 and strong16/64 .892605357 (skips narrow dip). Exact enclosure reconstructs .199844819 in3 fetches; quantized enclosure refuses because width uncertainty exceeds .001. This is an intended safety refusal, not a promise to fix every difficult relief feature.

```json
{
  "aggregate": {
    "monotoneexact2": {
      "accept": 1110,
      "total": 6400,
      "violations": 0,
      "mae": 0.0027871695305674315,
      "baseMae": 0.00279412331216785,
      "highMae": 0.0011677378917253596,
      "reads": 10.1559375,
      "baseReads": 11.28796875,
      "highReads": 20.02671875,
      "acceptedMae": 2.3019624244818e-16,
      "acceptedBaseMae": 0.0000400938758945304,
      "acceptedReads": 3.6414414414414416,
      "acceptedBaseReads": 10.22072072072072,
      "max": 1.1102230246251565e-14
    },
    "enclosureexact2": {
      "accept": 1128,
      "total": 6400,
      "violations": 0,
      "mae": 0.002784197526654562,
      "baseMae": 0.00279412331216785,
      "highMae": 0.0011677378917253596,
      "reads": 10.1121875,
      "baseReads": 11.28796875,
      "highReads": 20.02671875,
      "acceptedMae": 2.4548182635578177e-16,
      "acceptedBaseMae": 0.0000563165135508104,
      "acceptedReads": 3.6578014184397163,
      "acceptedBaseReads": 10.328900709219859,
      "max": 1.099120794378905e-14
    },
    "monotoneq2": {
      "accept": 1109,
      "total": 6400,
      "violations": 0,
      "mae": 0.002832016128145308,
      "baseMae": 0.0028368068941965097,
      "highMae": 0.0012126867770458083,
      "reads": 10.15703125,
      "baseReads": 11.288125,
      "highReads": 20.02671875,
      "acceptedMae": 0.00006196222102669155,
      "acceptedBaseMae": 0.0000896095634321881,
      "acceptedReads": 3.6402164111812443,
      "acceptedBaseReads": 10.222723174030659,
      "max": 0.00023744598983344023
    },
    "enclosureq2": {
      "accept": 1126,
      "total": 6400,
      "violations": 0,
      "mae": 0.0028291489397412493,
      "baseMae": 0.0028368068941965097,
      "highMae": 0.0012126867770458083,
      "reads": 10.11453125,
      "baseReads": 11.288125,
      "highReads": 20.02671875,
      "acceptedMae": 0.00006216968256423417,
      "acceptedBaseMae": 0.00010569624429928325,
      "acceptedReads": 3.6554174067495557,
      "acceptedBaseReads": 10.33303730017762,
      "max": 0.00023744582786988655
    },
    "monotoneexact4": {
      "accept": 2612,
      "total": 6400,
      "violations": 0,
      "mae": 0.0027329714670893345,
      "baseMae": 0.00279412331216785,
      "highMae": 0.0011677378917253596,
      "reads": 8.796875,
      "baseReads": 11.28796875,
      "highReads": 20.02671875,
      "acceptedMae": 2.5421402901743736e-16,
      "acceptedBaseMae": 0.0001498360675739533,
      "acceptedReads": 4.503828483920367,
      "acceptedBaseReads": 10.870980091883615,
      "max": 2.4313884239290928e-14
    },
    "enclosureexact4": {
      "accept": 2800,
      "total": 6400,
      "violations": 0,
      "mae": 0.0027109256054035956,
      "baseMae": 0.00279412331216785,
      "highMae": 0.0011677378917253596,
      "reads": 8.43203125,
      "baseReads": 11.28796875,
      "highReads": 20.02671875,
      "acceptedMae": 2.9981969288225435e-16,
      "acceptedBaseMae": 0.00019016618689002437,
      "acceptedReads": 4.646428571428571,
      "acceptedBaseReads": 11.174285714285714,
      "max": 2.4313884239290928e-14
    },
    "monotoneq4": {
      "accept": 2601,
      "total": 6400,
      "violations": 0,
      "mae": 0.0027802975947176425,
      "baseMae": 0.0028368068941965097,
      "highMae": 0.0012126867770458083,
      "reads": 8.81015625,
      "baseReads": 11.288125,
      "highReads": 20.02671875,
      "acceptedMae": 0.00005959543302483794,
      "acceptedBaseMae": 0.00019864176776715145,
      "acceptedReads": 4.497116493656286,
      "acceptedBaseReads": 10.872356785851595,
      "max": 0.00025190077459158466
    },
    "enclosureq4": {
      "accept": 2795,
      "total": 6400,
      "violations": 0,
      "mae": 0.0027604491585224,
      "baseMae": 0.0028368068941965097,
      "highMae": 0.0012126867770458083,
      "reads": 8.43875,
      "baseReads": 11.288125,
      "highReads": 20.02671875,
      "acceptedMae": 0.000058812519607430764,
      "acceptedBaseMae": 0.00023365670862865047,
      "acceptedReads": 4.645080500894454,
      "acceptedBaseReads": 11.178533094812165,
      "max": 0.00025190077459158466
    }
  },
  "adversarial": {
    "truth": 0.1998448190017293,
    "legacy": {
      "t": 0.8913816276668625,
      "reads": 10
    },
    "strong": {
      "t": 0.8926053569239717,
      "reads": 17
    },
    "exact": {
      "ok": true,
      "reads": 3,
      "t": 0.1998448190017294,
      "bound": 1.163834644136188e-10
    },
    "quantized": {
      "ok": false,
      "reads": 3,
      "reason": "width"
    },
    "knots": [
      0,
      0.5000250012500626,
      1
    ]
  }
}
```

Full group data in results.json; reproduce node monotone.mjs, node enclosure.mjs, node adversarial.mjs (plain JS). Source-only research / **HOLD for actual GPU**. First test explicit opt-in linear base LOD, known sampler sample error bound or conservative explicit texel reconstruction, before considering live engine integration. Respect existing default filter/heightmap authoring behavior and preserve all unsupported paths. No real-game FPS or photorealism claim.
