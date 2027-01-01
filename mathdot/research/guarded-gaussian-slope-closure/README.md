# Guarded Gaussian closure for authored normal-map slope microgeometry (CPU research)
 
Primary background: Marc Olano and Dan Baker, *LEAN Mapping*, I3D 2010, https://userpages.cs.umbc.edu/olano/papers/lean/lean.pdf ; Marc Olano and Antoine North, *Normal Distribution Mapping*, https://userpages.cs.umbc.edu/olano/papers/ndm/ndm.pdf . LEAN already uses common tangent-space slope means and second moments to filter Gaussian specular lobes. This research is not a reinvention or a claim of novelty for LEAN; it adds a restricted-domain mathematical **refusal criterion** for moment-matched Gaussian closure against an explicit Gaussian-mixture reference. No binary material/fiber model, no variance mip reconstruction, no engine code.

## Model and exact bound (real arithmetic)

Interpret each authored normal's finite positive-hemisphere ratio (n_x/n_z,n_y/n_z) as a slope in the same tangent frame (sign convention consistent). Let S be a nonnegative-weight normalized finite distribution of slopes in a known footprint and let its mean μ and covariance Σ be known. Intrinsic roughness is isotropic Gaussian slope variance σ²>0, independent of S. The unit-intrinsic-peak response at slope h is

K_S(h)=E exp(-||h−S||²/(2σ²)).

It is a normalized slope-density response (multiply by 1/(2πσ²) to recover the PDF). Moment-match G~N(μ,Σ). Convolution with the intrinsic Gaussian gives the exact closure response

K_G(h)=σ²/sqrt(det(σ²I+Σ)) · exp(-0.5(h−μ)^T(σ²I+Σ)^(-1)(h−μ)).

For a Beckmann convention exp(-s²/α²), equivalent anisotropic roughness along covariance eigenaxes is α_i=sqrt(2(σ²+λ_i(Σ))). This is not a claim that arbitrary surfaces or GGX slope distributions are Gaussian. Conversion to the actual Beckmann microfacet normal distribution multiplies the slope PDF by 1/h_z^4; masking, visibility, normal orientation variation, Fresnel, nonlinear shading and other materials are not modeled. The bound is for K only, not actual RGB error or full BRDF, especially not near grazing.

Proof: the unit-peak Gaussian kernel is the characteristic function of ω~N(0,I/σ²). For any unit direction v, |directional derivative of order m|≤E|ω·v|^m. In particular M_3≤2sqrt(2/π)/σ³ and M_4≤3/σ⁴. Taylor expand the shifted kernel about μ along each slope displacement. Constant, linear and quadratic moment terms cancel exactly between S and G because means/covariances match. Let M3S=E||S−μ||³ and M4S=E||S−μ||⁴. A Taylor remainder bound uniform in h gives

B3 = (2sqrt(2/π)/6σ³) · (M3S + M4G^(3/4)),
where M4G=(trΣ)²+2tr(Σ²) and E||G−μ||³≤M4G^(3/4).

If and only if the weighted S distribution is proved centrally symmetric around μ (or its entire third central moment tensor exactly zero), cubic moments also cancel and
B4=(M4S+M4G)/(8σ⁴).

Use min(B3,B4) for the proved symmetric subset, B3 otherwise. These bounds are independent of queried h; an asset/footprint/roughness-level decision can be precomputed. No assumption that mean + covariance can reconstruct a dense multimodal distribution. In particular, use an ordinary reference/fallback when chosen bound exceeds tolerance.

### Lower metadata overhead

If a trusted support radius R bounds every ||S−μ||, then M3S≤R trΣ and M4S≤R² trΣ. Can use this in the same bounds, requiring only μ, symmetric covariance, one conservative radius scalar, plus a proven symmetry indicator if applicable. Radius cannot be stored as an ordinary linearly interpolated mip value: for mixed known blocks use max_i(R_i+||μ_i−μ_mixed||), or a trusted global origin-radius plus ||μ_mixed|| (more conservative). Arbitrary hardware trilinear/anisotropic block mixing cannot inherit an unverified radius or symmetry flag. Existing LEAN-style moments are linearly filterable in raw form, but conservative radius/symmetry is a separate metadata contract. No positive claim for production GPU cache/channel overhead; evaluating bound and covariance reconstruction must be benchmarked. Choices: known fixed authored slope footprint or explicit conservative metadata only. No request for engine defaults.

## Held-out numerical experiment

600 synthetic footprints, each 64 equal-weight slope samples, 100 each of six families: two-lobed symmetric, anisotropic symmetric pairs, symmetric rings, Gaussian-like, skewed, and sparse outlier. Random intrinsic σ and spread ratio from 2^-6 to 2^-1 and 2^-5 to 2^1 respectively, rotation and mean variation. Symmetric cases explicitly generate equal-weight +/- pairs before translation; general cases never assume symmetry. Generate 160 held-out slope queries per footprint including the mean, random points spanning intrinsic and observed variance. Independent reference explicitly sums every individual Gaussian kernel. Compare covariance closure against plain mean-slope intrinsic lobe and isotropic trace-variance-matched Gaussian. These are mathematical baselines, **not** native Godot GGX, Toksvig or an exact renderer.

Gate tolerance 0.01 of intrinsic peak (before slope PDF / microfacet Jacobian). 96,000 direct comparisons, 0 observed theoretical-bound violations (1e-12 binary64 numerical slack), 322/600 footprints pass moment guard, 310 pass lower-metadata conservative radius guard. 51,520 accepted queries: mean absolute error 0.00005949, mean-normal baseline 0.00117994, isotropic variance baseline 0.00053810 (95.0% and 88.9% lower respectively). Max actual accepted 0.00482878. On refused footprints, unguarded closure would exceed threshold in 3,248 queries and reach 0.331344 maximum error. Acceptance rates concern these designed synthetic distributions only.

The exactly certified third/fourth-order bounds are real-arithmetic derivations; floating-point metadata/quantization, GPU precision, normal-map compression, real footprint selection, tangent frame consistency and full BRDF/visibility remain to be tested. Binary64 experiment did not use outward interval arithmetic. Recommendation: promising as a restricted **Beckmann-like authored slope filtering** branch, possibly using conservative radius with explicit metadata. No new GPU engine integration or broad GGX replacement until real materials, independent ground truth, projected highlights, angular/grazing behavior and cost are tested. Reject unsupported or ill-conditioned input; no silent output change.

```json
{
  "aggregate": {
    "footprints": 600,
    "accepted": 322,
    "radiusGuardAccepted": 310,
    "queries": 96000,
    "acceptedQueries": 51520,
    "candidateErr": 0.00005949215724211704,
    "normalErr": 0.001179940278358645,
    "isotropicErr": 0.0005381012626310361,
    "refusedFailures": 3248,
    "max": 0.004828784418752563,
    "refusedMax": 0.331343825589026
  },
  "by_family": {
    "two_lobes": {
      "footprints": 100,
      "accepted": 59,
      "queries": 16000,
      "violations": 0,
      "maxRatio": 0.49408442859462365,
      "acceptedMax": 0.004038841219286882,
      "acceptedBoundMax": 0.009614189616190882,
      "acceptedQueries": 9440,
      "candidateErr": 0.000056314606380811886,
      "normalErr": 0.0017996901582222223,
      "isotropicErr": 0.0011015133734395106,
      "ungatedRefusedFailures": 688,
      "refusedMax": 0.28836210552136493,
      "acceptedSymmetry4": 59,
      "radiusGuardAccepted": 58,
      "radiusGuardViolations": 0,
      "radiusGuardAcceptedMax": 0.003937993635707349
    },
    "anisotropic_pairs": {
      "footprints": 100,
      "accepted": 51,
      "queries": 16000,
      "violations": 0,
      "maxRatio": 0.22439585382051078,
      "acceptedMax": 0.0012631191448063683,
      "acceptedBoundMax": 0.008833027762636681,
      "acceptedQueries": 8160,
      "candidateErr": 0.00001378911014846509,
      "normalErr": 0.0014469213593120078,
      "isotropicErr": 0.0008627765813839443,
      "ungatedRefusedFailures": 106,
      "refusedMax": 0.04415777250739289,
      "acceptedSymmetry4": 51,
      "radiusGuardAccepted": 50,
      "radiusGuardViolations": 0,
      "radiusGuardAcceptedMax": 0.0011529241633043696
    },
    "symmetric_rings": {
      "footprints": 100,
      "accepted": 59,
      "queries": 16000,
      "violations": 0,
      "maxRatio": 0.35262357823924834,
      "acceptedMax": 0.0025402342556091195,
      "acceptedBoundMax": 0.008592592868228445,
      "acceptedQueries": 9440,
      "candidateErr": 0.00002258841539407609,
      "normalErr": 0.0014858821487478647,
      "isotropicErr": 0.00018945837736435712,
      "ungatedRefusedFailures": 303,
      "refusedMax": 0.1992864972210636,
      "acceptedSymmetry4": 59,
      "radiusGuardAccepted": 59,
      "radiusGuardViolations": 0,
      "radiusGuardAcceptedMax": 0.0025402342556091195
    },
    "gaussian": {
      "footprints": 100,
      "accepted": 50,
      "queries": 16000,
      "violations": 0,
      "maxRatio": 0.14102301794541258,
      "acceptedMax": 0.0005608491250516101,
      "acceptedBoundMax": 0.009488938686077763,
      "acceptedQueries": 8000,
      "candidateErr": 0.000016306743815997045,
      "normalErr": 0.0009348397237407421,
      "isotropicErr": 0.0002964356674512265,
      "ungatedRefusedFailures": 204,
      "refusedMax": 0.05480349400118259,
      "acceptedSymmetry4": 0,
      "radiusGuardAccepted": 45,
      "radiusGuardViolations": 0,
      "radiusGuardAcceptedMax": 0.0003815278228282981
    },
    "skew": {
      "footprints": 100,
      "accepted": 56,
      "queries": 16000,
      "violations": 0,
      "maxRatio": 0.4573249590425889,
      "acceptedMax": 0.0025904344671738855,
      "acceptedBoundMax": 0.009426883739504155,
      "acceptedQueries": 8960,
      "candidateErr": 0.00008745004714366507,
      "normalErr": 0.0007946688281173963,
      "isotropicErr": 0.00045069964082782954,
      "ungatedRefusedFailures": 602,
      "refusedMax": 0.21565580251319438,
      "acceptedSymmetry4": 0,
      "radiusGuardAccepted": 52,
      "radiusGuardViolations": 0,
      "radiusGuardAcceptedMax": 0.00226112500425546
    },
    "outlier": {
      "footprints": 100,
      "accepted": 47,
      "queries": 16000,
      "violations": 0,
      "maxRatio": 0.632436065074429,
      "acceptedMax": 0.004828784418752563,
      "acceptedBoundMax": 0.009015309731162666,
      "acceptedQueries": 7520,
      "candidateErr": 0.00017203004040056342,
      "normalErr": 0.00044799092837712404,
      "isotropicErr": 0.00027741924170775515,
      "ungatedRefusedFailures": 1345,
      "refusedMax": 0.331343825589026,
      "acceptedSymmetry4": 0,
      "radiusGuardAccepted": 46,
      "radiusGuardViolations": 0,
      "radiusGuardAcceptedMax": 0.004609912081626533
    }
  }
}
```

Run `node experiment.js` (no dependencies).
