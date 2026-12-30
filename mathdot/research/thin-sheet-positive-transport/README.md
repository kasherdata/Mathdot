# Thin sheet positive transport: physically authored backlighting tier (research only)

A backlit leaf should not be an evenly glowing green sticker. Its illumination should change as wind tilts it or the sun moves; thick veins and thinner lamina respond differently. The same directional effect may be useful for explicitly authored thin paper/diffusing sheets. This research does not replace arbitrary foliage, cloth, skin, velvet sheen, clearcoat, or wet-film shaders.

Public primary references:
- Hanrahan & Krueger, *Reflection from Layered Surfaces due to Subsurface Scattering* (1993): https://graphics.stanford.edu/papers/subsurface/ (layer transport, single scatter, Monte Carlo, measured leaves).
- Jacquemoud & Baret, *PROSPECT: A model of leaf optical properties spectra* (1990): https://www.sciencedirect.com/science/article/pii/003442579090100Z ; Féret et al., PROSPECT-4/5: https://www.ipgp.fr/~jacquemoud/publications/feret2008.pdf (real plant optical structure/biochemistry).
- Filament's official material documentation https://google.github.io/filament/main/materials.html distinguishes thin diffuse transmission (opposite-side Lambertian) from refraction, and https://google.github.io/filament/main/filament.html discusses wrap diffuse for cloth.
- Public Epic two-sided foliage description https://dev.epicgames.com/documentation/unreal-engine/shading-models-in-unreal-engine describes light transmitted through leaf surfaces. No proprietary code used.

## Actual current native comparison
Mathdot base ac0e24adbae937785a19ff09f02256884a2acc6b; source `servers/rendering/renderer_rd/shaders/scene_forward_lights_inc.glsl` blob 2449897c99e8b445f24aef0a15e0639c1e0cc0d0:
- 33–51 generic/skin SSS, generic transmission is an exponential of shadow-derived depth and boost minus NdotL; 181–189 accumulates this contribution.
- 221–249: Lambert wrap scales max(0,NdotL+roughness)/(1+roughness)^2; BACKLIGHT adds a tint times complement of the diffuse light (thus strictly constant on the back side for Lambert). 637–672, 891–912,1229–1264 show local/area-light shadow-depth dependence; 1292–1294 has separate area-light BACKLIGHT.
- `forward_clustered/scene_forward_clustered.glsl` blob d001bd4c55423da97066524ae892c890f3f6e7e7, 989–991,1208–1211,1345–1346,2729–2778, both SSS and transmittance enabled for that term, shadow-derived path.
The benchmark isolates the base directional backside diffuse terms on equal material channels, NOT actual stock full renderer or shadow pipeline, full GGX and environment omitted. Fitted BACKLIGHT, Lambert BTDF, native wrap family and generic SSS-shaped law receive ideal fitted material-dependent tints; generic SSS gets additional optimal directional path scale/boost sampled over training. Current native options remain valid fallback and often adequate artistically.

## Reference model and derivation
Homogeneous, planar, index-matched boundaries with no interface reflection, isotropic elastic scattering, no polarization, no coherent interference, scalar per wavelength or declared independently fitted color band. Total extinction optical thickness t>0 and single-scatter albedo w in [0,1]. No assumptions about real plant n,k, thickness, mesophyll or pigments inferred; these must be fitted from measurements or authored. Angular azimuth independence holds only for isotropic scattering. The unscattered ray exits with ballistic probability exp(-t/mu_i); this is **not** part of diffuse BTDF. Actual visible transparency and shadow transport are separate. Major transmission may be omitted intentionally in opaque approximations, not silently converted into diffuse energy.

Divide dimensionless optical depth [0,t] into symmetric cells [z_j,z_{j+1}], widths h_j; use cosine-graded boundaries to resolve grazing entry. For first collision incident external cosine mu, define
`p_j(mu)=[exp(-z_j/mu)-exp(-z_{j+1}/mu)]/sqrt(h_j)`.
Photon probability kernel to another collision is E1(|x-y|)/2 (isotropic exponential flights); E_n is generalized exponential integral. Finite-cell projection K is double integral kernel over two cells divided by sqrt(h_j h_k). Diagonal numerator is h+E3(h)-1/2; off-diagonal numerator is [E3(|hi_j-lo_k|)+E3(|lo_j-hi_k|)-E3(|hi_j-hi_k|)-E3(|lo_j-lo_k|)]/2. Positive symmetric K, nonnegative collision probability and finite escape probability. Probability closure follows by including absorption, outgoing integration and ballistic path. The scattering series sums to A=(I-wK)^-1, with front/back reversal operator J. Scattering BSDFs:
`pi*f_R = w/4 * p_i^T A p_o`
`pi*f_T = w/4 * p_i^T A J p_o`.
Directional radiance factor g=pi*f*mu_i. Symmetry and J commuting with A yield reciprocity; every contribution nonnegative. In the ideal arithmetic of this finite-cell model, diffuse reflection + transmission + absorption + ballistic = 1 for every incidence angle. This is a convergent finite-cell transport approximation, **not** an exact continuum solution. RGB bands separate, not a full spectral light solver.

### Independent verification / numerical
- 42 t,w combinations t=.075,.2,.5,1,2,4,8 and w=.15,.4,.65,.85,.97,1; 1024 training pairs, 2048 held-out uniform cosines .015..1, plus 2048 grazing stress pairs .0005..1 per case. All 86,016 ordinary and 86,016 grazing pairs each evaluate reflection and transmission. 256 vs 512-cell ordinary mean relative differences .002486% R, .006191% T; worst .012932% R/.052740% T. Twelve independent 512 vs 1024 grazing cases worst .176467% R/.016024% T. 512-cell reference energy error ≤7.59e-12.
- Independent 6.3 million random photons (six isotropic and 12 HG negative controls, 350,000 per configuration); compare directional exit histogram bins, absorption, ballistic. Isotropic maximum absolute single-bin probability error .000910; total L1 <=.006865. HG anisotropy g=±.55 violates isotropic scope (max single-bin difference .07413; distribution total L1 up to .31097). Not a statistical guarantee; independent deterministic and stochastic convergence support reference.
- No GPU or actual leaf measurements. Visual image compares synthetic directional leaf silhouette with authored two-profile vein/lamina blend, three moving incident light directions, same exposure. Reference and coarse candidate distribute the highlight across leaf curvature; oracle-fit constant backside does not.

| Backside scattering factor g | Mean relative L2 | Worst relative L2 |
|---|---:|---:|
| Fitted native BACKLIGHT constant | 58.775% | 88.560% |
| Fitted opposite-side Lambert (strong basic comparator) | 39.950% | 75.111% |
| Fitted wrap diffuse family | 85.837% | 99.066% |
| Fitted generic SSS-shaped exp(-k/mu_i) times boosted angular term | 34.394% | 64.919% |
| 16 graded cells, all scatter orders | 1.992% | 16.876% |
| 32 graded cells | .5107% | 4.3243% |
| 64 graded cells | .1283% | 1.0891% |

Metric per material relative L2 of the direct radiance factor g; extremely dark transmission can inflate relative error; JSON includes max absolute error. Same direction training/held-out across profiles. Wrap/SSS are not intended as exact thin-sheet optical models; no design criticism of their other purposes.

## Practical GPU candidate: authored positive two-dimensional material table
Offline use 512 cell reference; per channel create symmetric positive table F_R and F_T of pi*f on uniform u=sqrt(mu) grid; zero-coordinate entry sampled at mu=.00025 rather than singular continuum horizon (tested queries min .0005), pack symmetric entries to FP16. Hardware bilinear in u coordinates, then multiply by mu_i/pi and external light. Across both sides can store two RGB RGBA16F layers (one lookup selected by geometric front/back relation, no need both for simple direct light). 33x33=17,424 bytes/profile; 65x65=67,600; 129x129=266,256. Texture array material profile index, no mip filtering/automatic compression; per material profile authored static t,w. Two square roots (view reusable) and one bilinear fetch per light; real GPU cost unknown. Multiple spectral channels precompute separate matrices; RGB is an approximate independent-band model.

### Energy guard for quantized tables
Bilinear symmetry means reciprocity and nonnegative values survive exact interpolation. For packed R+T table Z(u_i,u_o), compute exact row integral S(u_i)=2 integral_0^1 mu_o Z dmu_o=4 integral_0^1 u_o^3 Z du_o. Piecewise-linear rows make exact polynomial integration trivial; interpolated S is linear in u_i per grid interval. Need S(u)+exp(-t/u^2) <=1. For every interval or refined subinterval [a,b], max S endpoint x and ballistic at b gives conservative uniform scale gamma=min(1, min_intervals (1-exp(-t/b^2))/x). Scale both R/T tables equally by gamma **as material scalar after lookup**, preserving symmetry; clamp gamma with conservative rounding in production. This proof covers mathematical bilinear interpolation and ballistic delta but NOT GPU precision, independently added surface specular, or added legacy diffuse/backlight terms. The refined offline bound subdivides each interval into 32 for sharper cap without runtime cost. One interval per node unnecessarily dims t=.075, w=1 by up to 6.48% at 65 nodes. Refined cap min .99712, same lookup cost. Ideal packed interpolation energy guard measured across grazing and ordinary domain + ballistic, max total .9999664 for 65; mathematical proof extends to continuous exact interpolation on [0,1]. Below tested horizon angular accuracy not established.

| Guarded packed table | Ordinary R mean/worst | Ordinary T mean/worst | Grazing R mean/worst | Grazing T mean/worst |
|---|---:|---:|---:|---:|
| 33 | .106%/.628% | .168%/.955% | 2.325%/2.849% | .182%/.996% |
| 65 | .0372%/.258% | .0517%/.2698% | .875%/1.084% | .0559%/.2984% |
| 129 | .0203%/.1193% | .0236%/.1210% | .1878%/.2327% | .0249%/.1279% |

Candidate comparisons use disjoint seeded angle sequence from base experiment, same material profile grid. Coarse original guard results and refined guard are separately preserved. No measured speedup.

### Compact positive alternative
K>=0 elementwise; B=(I-wK)^(-1/2)=sum nonnegative binomial coefficients times (wK)^k, hence B is nonnegative, symmetric, commutes with reversal. Features b(mu)=B p(mu), front dot b_i*b_o; back dot b_i*J b_o. Same angular lookup vector represents both sides via reversed component ordering. Pack each channel's feature vector in FP16; theoretical positivity persists. 32 components x65 nodes x3 channels ~12,480 bytes (no padding), but 8 RGBA fetches per spectral channel per queried direction, 32-term dot; 16 feature components cheaper but less accurate. 32 x65 original interval guard yields mean ordinary R/T .640%/.960% and worst ~6.45% mainly guard; due extremely grazing cell inaccuracies, mean grazing R 8.35%, worst 26.77%. Thus 2D LUT is preferred runtime path; lower memory feature tier only when GPU confirms benefit. Future refined cap adaptation possible; not yet tested.

### Exact-single plus coarse multiple scatter: option for high precision offline
At grazing reflection the finite-cell error is dominated by exact first collision's sharply localized exponential product. For g=pi*f*mu_i:
`g_R1=w/4 * mu_i/(mu_i+mu_o) * [1-exp(-t*(1/mu_i+1/mu_o))]`;
let a=t/mu_i,b=t/mu_o,d=|a-b|;
`g_T1=w/4 * b*exp(-min(a,b)) * (-expm1(-d)/d)` with limit 1 at d=0.
Then add coarse multiple transport using A-I (nonnegative Neumann series). 32-cell mixed approach grazing R relative mean .14676%, worst .84570%, vs ordinary all-order coarse grazing 7.689%/25.921%; ordinary T mean .4438%, worst4.2742%. Single-only lacks multiple scatter (mean T 44.08% relative error). Hybrid retains positive/reciprocal scatter but **not proven conservative** since swapping the integrated single term changes cell energy accounting. Prefer table with explicit guard; hybrid may serve future analytic decomposition, not production now.

## Refusal/validation
- Inconsistent optical profiles, measured or authored anisotropic phase, woven openings/direct line-of-sight, specular waxy cuticle, directional fibers, asymmetric layered faces, strong curvature within footprint, stacked actual leaves, external refraction, lateral translucence and multiple scattering between surfaces require separate models. HG controls above demonstrate failure of isotropic assumption. Existing roughness normals cannot prove optical symmetry or isotropic phase. Thin layer doesn't imply microscopic or homogeneous. PROSPECT/FASPECT characterize real structural/pigment layers and upper/lower differences; do not claim the synthetic parameters approximate them.
- Geometric front/back must use oriented geometry, not arbitrary normal-map sign flips. Native shadow path needs transmit from actual source side, occlusion by other solids, separate ballistic/unscattered treatment and correct foliage appearance. Do not fake light behind occluders, bypass shadows or multiply illumination twice. For opaque shader specialization omitted ballistic simply loses that energy, cannot promise physically correct curtain transparency.
- Table energy alone excludes other BRDF lobes; integrate/refit/cap if top specular or other terms present. Keep default and legacy unchanged; no automatic classifier.
- Area lights integrate directional BSDF, environment convolution is more involved; no constant ambient or IBL substitution declared. Real shadows/transmission and multiple overlapping leaves must be tested.
- Claude A/B: authored planar leaf at known t,w, exact isotropic slab reference, wind-tilt camera/sun sequence, synthetic directional/corner/backside/bright white/HG negatives; then a dense actual forest/foliage scene at normal gameplay and moving directional sun/point light. Evaluate measured GPU timestamps, texture cache and bandwidth, visible errors and energy in measured captures, native fallback identity. Start direct diffuse-only render path in isolated fixture and leave ambient/SSS/stock additive terms out to avoid double-counting. If visually worthwhile offer adjustable 33/65/129 quality and default off; scope to explicit profile. No PC, production runtime source, board, main or ledger modifications.

Reproduction: `python study.py`, `python monte.py`, `python convergence.py`, `python features.py`, `python matrix.py`, `python hybrid.py`, `python visual.py > preview.b64` (NumPy SciPy Pillow). `matrix_original.py` reproduces initial overly conservative unrefined guard. All results regenerate JSON; preview is base64 PNG, SVG embeds same.
