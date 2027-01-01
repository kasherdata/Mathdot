# Guarded variable-density transmittance footprint metadata (HOLD)

Research-only synthetic CPU/V8 fixture; no engine code, GPU run, game assets, texture importer change, shader change, timing or production-memory claim. Branch base `93e3365b6e1eb56232e86a4a79142f423966be32`.

## Motivation and source

For a finite footprint distribution of optical thickness `τ≥0`, the physically relevant transmission through that mixture under density/path-scale multiplier `s≥0` is the weighted arithmetic mean `T(s)=E exp(-s τ)`, not `exp(-s E τ)`. The latter underestimates transmission by Jensen. For a **fixed** known density/scale, storing the actual average transmission is preferable; there is no reason to reconstruct it from moments. This lab asks whether four stored values can summarize a footprint for a *changing, known, spatially uniform* multiplier, and refuse when the footprint is too ambiguous.

Mathematical provenance: [Alpöge–Claude/Sernau readable formal proof, `MeanValueAndTaylor.lean`](https://github.com/lsernau/grh-lean/blob/main/grh/src/Lib/General/Analysis/MeanValueAndTaylor.lean) develops classical Taylor-series rescaling, powers and mean-value lemmata. This is motivation for considering rescaling and Taylor error, **not** the source of the quadrature theorem and not a transfer of an RH-specific result. Actual classical quadrature sources: G. Golub (1974), [Bounds for matrix moments](https://doi.org/10.1216/RMJ-1974-4-2-207), and P. Boito (2010), [Quadrature rule-based bounds for functions of adjacency matrices](https://doi.org/10.1016/j.laa.2010.03.035). The latter studies exponential functions and Gauss–Radau bounds in the different matrix/graph context. This fixture implements scalar two-node moment bounds on optical depth. No originality claim is made for these mathematical techniques.

## Real-arithmetic reference methods

### Option M: four moments/support values

Store `a=min τ, b=max τ, μ=E τ, v=Var τ`, or valid conservative lower/upper support in place of exact extrema. If `v=0`, the distribution is constant (in exact arithmetic). Otherwise strict interior mean and valid moments satisfy `0<v≤(μ-a)(b-μ)`.

For the **upper** Radau rule, take two nodes `a` and `c=μ+v/(μ-a)`; node a's weight is `p_a=v/((μ-a)^2+v)`. The two nodes/weights match moments of order zero, one, and two exactly. For the **lower** rule, take nodes `b` and `d=μ-v/(b-μ)`, with weight `p_b=v/((b-μ)^2+v)` at b. Then

    L = p_b exp(-s b) + (1-p_b) exp(-s d)
    U = p_a exp(-s a) + (1-p_a) exp(-s c).

For `f(x)=exp(-s x)` and `s>0`, `f'''(x)<0`. Its quadratic Hermite interpolant at a and double node c has remainder `f'''(ξ)(x-a)(x-c)^2/6≤0`, so it upper-bounds f over the support. The interpolant integrates exactly with the moment-matched quadrature rule and agrees with f at both nodes. At b and double node d, `(x-b)≤0` reverses the sign, giving the lower bound. At s=0, transmission is 1. These bounds are sharp over all distributions with the given first two moments and conservative support interval. If both endpoints must have nonzero mass, sharpness need not be attained but ambiguity can still be nearly as large (see control).

### Option L: four exact log-transmittance anchor values

Same scalar storage for the comparison: store `log T(s_i)` at scales `s_i=.25,1,3,8`; `log T(0)=0` is implicit. Since `τ≥0`, `T(s)` decreases and `log T(s)` is convex by Hölder or its nonnegative tilted-measure variance second derivative. Between adjacent anchor samples, the chord in log-space upper-bounds log T; the preceding and following secants extrapolated into the interval lower-bound it wherever available. Monotonicity also gives the right-anchor log as a lower bound. Exponentiate lower/upper logs to get a transmission bracket. This option is not extrapolated outside [0,8].

Return midpoint/radius of a valid bracket and accept only when radius ≤.0025 in absolute transmission units. For comparison the Taylor estimate of `T(s)` is `exp(-sμ)(1+s²v/2)` clamped to [0,1]; its real error bound is `s³ exp(-sa) max(μ-a,b-μ) v /6`, using `E|τ-μ|³≤max|τ-μ| v`. Jensen estimate is comparison only, not an accepted guarded route.

### One-encoding selection

At import, compute both representations temporarily; store *one* four-value encoding and its mode, maximizing guard coverage over 17 linear and 17 log-spaced pilot scales, breaking ties by summed radius. This defines a workload-dependent choice, not a universal optimal compressor. Earlier pilot of only logarithmic scales had worse behavior on broad distributions; the final mixed pilot aligns with the simulated workload, with different random query locations, not a blinded distribution test. An eight-value hypothetical query-by-query oracle is only a reference, not an equal-storage method.

## Binary64 reference and naive FP32 negative

Run `node run.cjs > regenerated-results.json`. `results.json` records the complete V8 output. Eight synthetic distribution families (constant, narrow, binary, bimodal, continuous, outlier, zero holes, high opacity) ×120 deterministic seeds per family ×36 independent query scales =34,560 queries. The oracle is a direct weighted sum of exponentials. These are synthetic distribution/value ranges, not authored asset distribution statistics.

| Method | Accepted / 34,560 at 0.0025 radius | Coverage | Mean absolute error on accepted queries |
| --- | ---: | ---: | ---: |
| Taylor guard | 15,633 | 45.23% | 3.4863e-5 |
| Radau guard | 26,833 | 77.64% | 6.1105e-5 |
| Anchor guard | 26,479 | 76.62% | 8.8771e-5 |
| Single stored encoding + mode | 28,739 | 83.16% | 5.5966e-5 |
| Eight-value query oracle | 29,964 | 86.70% | 5.2624e-5 |

No binary64 bracket violations over the stated 1e-10 fixture slack. Hybrid worst accepted absolute error .002390612. Binary distribution is represented exactly by moment quadrature to numerical error (4,320 accepted vs anchor 2,978); broad zero-hole distribution is better served by anchors (1,308 accepted vs moments 177); the hybrid refuses 3,012 zero-hole queries. On outlier family selecting anchor often beats moments. Query-wide metrics in JSON include approximations which would be refused, and are not proposed output quality.

Matching-metadata negative: distributions `(.203 at 0, .792 at 2.5, .005 at 4)` and `(.005 at 0, .792 at 1.5, .203 at 4)` have identical exact minimum, maximum, mean 2, variance 1.03. At s=2 their transmissions are .2083381313 and .0444994571, a gap .1638386743. The bracket [.0408665542,.2099712211] has radius .0845523334 and refuses the .0025 tolerance. This demonstrates information loss, not a defect to conceal with aggressive approximation.

Direct float32 rounding of metadata followed by the naive binary64 formula **fails containment**, though errors are small in this fixture. Moment path: 2,052 invalid/refused, 5,120 accepted containment failures at 1e-10 slack, max 2.08113e-8. Anchor path: 1,606 invalid/refused, 2,064 accepted containment failures, max 2.00677e-8. These are intentional negative controls, not claims of tolerance violations above .0025. Do not treat ordinary float32 metadata as exact.

## Conservative FP32 metadata and outward binary64 reference

Run `node float-metadata.cjs > regenerated-float-results.json`. `float-results.json` records the full output of the additional test. This is a bounded **CPU interval implementation** of the stored four-float metadata, not a shader. At import, the input τ and nonnegative weights are exact finite binary64 values. The interval reduction computes normalized weights implicitly by dividing the weighted sums by the positive interval of total weight (no assumption that binary64-normalized weights sum exactly to 1). Mean/central variance use outward interval operations; exact constant cases are handled separately. Log anchors use interval direct weighted exponential reduction then interval logarithm. For each ideal metadata interval, pick a nearest representable float32 center and **only accept encoding if the whole import interval is contained in the interval between its preceding and succeeding representable float32 neighbors**. A decoder reconstructs these bins from the stored centers. If no encoding can be validated, refuse it. Malformed shapes, nonfinite input, negative weights, nonpositive total weight, exceptional interval operation and unsupported range are refused.

Each primitive +, -, *, / is bounded by the next representable binary64 value outward from its IEEE round-to-nearest result (software DataView neighbor operations). Exponential and logarithm are **not** assumed correctly rounded by a library: for `0≤y≤200`, dyadically reduce exp(-y) to `0≤t≤.5`, enclose via the alternating degree-17 lower and degree-18 upper Taylor partial sums and outward squaring. For log of a positive number at most 1, dyadically reduce to m in [1,2), use `z=(m-1)/(m+1)`, sum the first 22 terms of `2 Σ z^(2j+1)/(2j+1)`, and enclose the positive tail by `2 z^45/(45(1-z²))`. The same construction encloses log(2); restore scale using integer multiples. All arithmetic in these series is interval arithmetic. In the meaningful domain t≤.5 and z≤1/3 justify the monotone alternating/positive series bounds. If the interval evaluation cannot stay in its supported domain (including exp arguments above 200), refuse rather than extrapolate; this is not a general-purpose interval transcendental library.

For moment decoding, use the *outer* support bounds of the endpoint bins, intersect mean/variance with their valid ranges, evaluate Radau nodes/weights as intervals, and conservatively intersect with the basic support-transmission range. If a denominator could cross zero, the support bracket can suffice; if an interval operation fails, refuse. For anchors, evaluate secant formulas with interval-valued logs, use lower endpoints of lower bounds and upper endpoints of upper bounds, and exponentiate with outward intervals. Midpoint is binary64 and radius is rounded outward (largest endpoint distance). The fixture computes all of this in V8 binary64 and assumes correctly rounded elementary IEEE binary64 operations, preserved subnormals, and no shader fast-math/flush-to-zero effects. It does not infer validity of arbitrary decoded metadata: valid importer provenance is mandatory.

Ten families ×24 seeds ×24 disjoint query scales =5,760; the 8 previous distribution types are supplemented by near-constant and extremely tiny-depth stress families. Results:

* 5,083 accepted (88.25%) and 677 refused at radius .0025; worst observed absolute error .002041376, accepted mean 4.64844e-5.
* No observed containment violations against the directly summed (independent approximate) binary64 oracle. Additionally for 480 queries the full weighted reference is itself enclosed with the interval exponential reduction; candidate brackets contained all oracle intervals to stated tolerance (max recorded oracle excess zero, max oracle width 2.80886e-14).
* 216/240 moment encodings and 216/240 anchor encodings validated. Near-constant variance bins could not be validated for all 24, but all corresponding anchor encodings passed; tiny depths had anchor logs too close to zero for certification relative to float32 bin widths, so all 24 anchor encodings refused while moment representation passed.
* Negative weight, malformed stored shape/nonfinite, and an out-of-range huge-depth query refused; no claim that every finite magnitude or arbitrary imported metadata is supported.

**HOLD:** This is numerical evidence for bounded CPU reference semantics plus exact-real inequalities, not general FP32 shader correctness. The interval implementation is intentionally expensive and not timed. Actual runtime use would require a concrete format (outward metadata intervals or sufficient guard margins, validated native transcendental behavior, separately justified encoding of uncertainty), actual authored texture/volume distributions, comparison against optimally placed direct transmission samples or a simpler fixed-scale mip, explicit fallback when guard refuses, and native GPU cost, filtering and visual validation. Do not linearly interpolate mixed representations in hardware; interpolation, LOD transitions, quantization/compression beyond this FP32 center scheme, variable multipliers within a footprint, light path deformation, correlated lighting/visibility, disocclusions, multi-medium composition and arbitrary texture reconstruction are outside the tested model. No production defaults.
