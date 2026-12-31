# Math source batches, read one by one

Read on 2026-12-31 by Claude: all 248 texts that hold readings of public proof libraries, on `mathdot-4.8` or on a `review/` branch. Two questions for each: can it make frames far cheaper, or give far more apparent geometry?

**How they were read.** With the parts that repeat in every batch removed, and long texts shortened to their findings. The original papers and proofs were not read, and no proof was run.

**Result.** One idea came out, ground raised by a sweep along screen lines, and it lost to ordinary relief: see [README](README.md#raised-ground-from-one-height-per-pixel-works-but-not-worth-it). Nearly everything else is error bounds, compression checks, or statements about sizes far beyond a frame. They help to check a method; they don't make one cheaper.

## Texts 0 to 176, by group

| Texts | What they hold | Idea? |
| --- | --- | --- |
| 0 to 4 | Anthropic's proof library: a register of works and some deeper readings. Tight frames, Gaussian bounds, signatures from number theory | no |
| 5 to 14 | GLn library, batches 60 to 510. Radial moments of a pixel's footprint, high order differences, products of rotations, weights that sum to one, positive kernels, planar winding cover of triangulations | no |
| 15 to 88 | GLn library, 74 readings of about 50 works each, one topic per file (the topic is the file name). Error bounds, filter tails, lookup table guards, quantization with kept means, lattices | no |
| 89 | Index of techniques in the GLn library | no |
| 90 to 126 | Google's proof library: inventory (24,834 works by title and summary), screening notes, a few small studies | no |
| 127 to 140 | Small studies from Google's library: triangle sampling, range safe bicubic, distance variance guard, two row contact solve | no |
| 141 | GRH library: sums and spectral bounds | no |
| 142 to 173 | OpenAI's proof collection (382 families, 764 papers): Fourier circuits, matrix and tensor multiplication exponents, percolation, algebraic geometry, Kakeya sets, planar embeddings. Statements about the limit of huge sizes | no |
| 174 to 176 | Google's library, works 1 to 900: range rule for signed filters, compression that keeps peaks and valleys, room echoes from mirror images | no |

## Texts 177 to 247, one by one

These are the numbered readings of Google's library. The number in the name is the running count of works.

| Text | What it holds | Idea? |
| --- | --- | --- |
| `public-proof-intake-930` | Momentum in spring steps, line integrals of haze, slow decay on edge graphs | no |
| `public-proof-intake-960` | Determinant as a volume test, clamping to a ball, projection steps | no |
| `public-proof-intake-991` | Cut off propagators, windowed interpolation, sparse impulses, curve frames | no |
| `public-proof-intake-1022` | Few weighted samples on a graph, a Gaussian footprint cut by an edge, summing before upsampling | no |
| `public-proof-intake-1052` | Stratified samples with a control term, merging two nodes, row sum matrices | no |
| `public-proof-intake-1083` | Nearest pair of perpendicular vectors, conic fits, slab transport | no |
| `public-proof-intake-1110` | Fourier modes from averages, smoothed hinge, actual tensor fibers, tangent fields on a sphere | no |
| `public-proof-intake-1137` | Powers of band matrices stay local, matching points on a line, distances after projection | no |
| `public-proof-intake-1165` | Memory integrals, small cut cells, rotation products, quantized updates | no |
| `public-proof-intake-1195` | Polynomials over triangles, normalized fits, iterative refinement | no |
| `public-proof-intake-1255` | Tilted lens blur, fluid positivity, beam derivatives | no |
| `public-proof-intake-1315` | Best sampling density for a known spectrum, how much energy K coefficients can hold | no |
| `public-proof-intake-grumbus-1376` | Haze derivatives, limiters, sampling discrepancy, pivoted Cholesky | no |
| `public-proof-intake-grumbus-1436-perf` | A radiance counterexample, positive stencils, spherical designs, Bernstein ranges | no |
| `public-proof-intake-grumbus-1486-optics` | Lost detail can't be recovered from averages, thin film energy, caustic similarity, Gaussian tails | no |
| `public-proof-intake-grumbus-1536-positive` | Thinning a light list while keeping its moments, mean of a directional lobe | no |
| `public-proof-intake-grumbus-1559-filtering` | Three point Gaussian rule, spectral intervals, alias split | no |
| `public-proof-intake-grumbus-1588-compression` | Codebooks with shared tables, optimal quantizers, entropy coding, budgets | no |
| `public-proof-intake-grumbus-1617-tensor-memory` | Error growth in quantized history, multiway truncation, sampled rows and columns, prefix sums | no |
| `public-proof-intake-grumbus-1647-sparse-transport` | Trapezoid error, random projection, streaming SVD, low rank inverse updates | no |
| `public-proof-intake-grumbus-1670-positive-guards` | Repeated windows, Toeplitz tails, randomized lattices, nonnegative factors | no |
| `public-proof-intake-grumbus-1695-positive-weathering` | Diffusion as an average of positive steps, conservative layer exchange | no |
| `public-proof-intake-grumbus-1719-optical-decoder` | Samples per ring, decoder error, chart weights, packed Fourier transform | no |
| `public-proof-intake-grumbus-1746-cross-domain` | Error outside the fitted range, projections that conserve a sum | no |
| `public-proof-intake-grumbus-1773-local-approximation` | Taylor cells, aligning two bases, error the basis can't see | no |
| `public-proof-intake-grumbus-1800-positive-mixtures` | Curvature of haze mixtures, sampling without replacement, monotone fits | no |
| `public-proof-intake-grumbus-1827-angular-filtering` | Blurred angles as damped modes, lattice aliases, correlated filter noise | no |
| `public-proof-intake-grumbus-1854-spectral-bounds` | Box averages of Walsh terms, spherical designs, product graphs | no |
| `public-proof-intake-grumbus-1880-positive-spectral` | Which moments are possible, best shared proposal for several channels | no |
| `public-proof-intake-grumbus-1906-operator-accuracy` | Fourier energy, phase space masks, unstable moment inversion | no |
| `public-proof-intake-grumbus-1933-structured-memory` | Damped spectra, Gauss rules, tables that separate | no |
| `public-proof-intake-grumbus-1959-polynomial-response` | Shifted sample families, derivative products, fit stability | no |
| `public-proof-intake-grumbus-1988-structured-projection` | Endpoint error of projections, polynomial kernels, stalled modes | no |
| `public-proof-intake-grumbus-2018-numerical-safeguards` | Error budgets of accelerated solvers, random orders, tree depth | no |
| `public-proof-intake-grumbus-2043-spectral-safeguards` | Exact inner products from few samples, dual bases, missed jumps | no |
| `public-proof-intake-grumbus-2069-conditioned-conservation` | Condition numbers multiply, conservative shallow water, subset choice in trees | no |
| `public-proof-intake-grumbus-2095-sparse-dynamics` | Difference pyramids, tiled sparse matrices, moving convex sets | no |
| `public-proof-intake-grumbus-2121-weighted-approximation` | Weighted top K, sorting under symmetry, Hermite interpolation, hanging chains | no |
| `public-proof-intake-grumbus-2147-residual-certificates` | Residual equals error, random edges, friction without chatter | no |
| `public-proof-intake-grumbus-2173-curvature-compact` | Crest curvature of waves, precision versus missing basis, tree flows | no |
| `public-proof-intake-grumbus-2199-finite-precision` | Half precision limits, near Toeplitz inverses, rank cuts | no |
| `public-proof-intake-grumbus-2228-structured-updates` | Labels that can't change, sliding window updates, smooth splines | no |
| `public-proof-intake-grumbus-2256-solver-basis` | Legendre energy, inverse update signs, layered block transforms | no |
| `public-proof-intake-grumbus-2285-oscillatory-basis` | Integrals of fast waves, block mixing, waves end at a finite front | no |
| `public-proof-intake-grumbus-2315-fading-structure` | Mirrored edges, fading memory, phase and amplitude | no |
| `public-proof-intake-grumbus-2345-residual-moments` | Gaussian derivatives, when a residual bounds an error, nearest points on a ray | no |
| `public-proof-intake-grumbus-2375-discrete-energy` | Verlet energy, numbers near zero, control variates | no |
| `public-proof-intake-grumbus-2403-conditional-radial` | Layers of a lattice, curve frames, error growth of rollouts | no |
| `public-proof-intake-grumbus-2432-signed-optics` | Refraction through three sides, powers of low rank matrices, Gram error | no |
| `public-proof-intake-grumbus-2461-sparse-equivariant` | Rotating a signal once, band Hessians, hard thresholds | no |
| `public-proof-intake-grumbus-2489-angular-moments` | Mean of an absolute cosine, centered compression, bounds for haze, nested matrices | no |
| `public-proof-intake-grumbus-2521-positive-products` | Transparency from summed opacity, noise covariance, spectral memory | no |
| `public-proof-intake-grumbus-2553-moment-mixtures` | Balancing a small decoder, mixing moments in mipmaps, complete graphs | no |
| `public-proof-intake-grumbus-2586-angular-duality` | Elliptic angle integrals, random access grammars | no |
| `public-proof-intake-grumbus-2622-localized-fourier` | Boxed waves, angles of random crossings, sight lines over a skyline (this one led to the raised ground test) | tested, failed |
| `public-proof-intake-grumbus-2658-radial-overlap` | Compact radial bumps, contact overlap, radial potentials | no |
| `public-proof-intake-grumbus-2697-structured-fields` | Poisson on a disc, separable transforms, elastic rotations | no |
| `public-proof-intake-grumbus-2731-conservative-fields` | Independent factors, cut cells that conserve, polynomial fits | no |
| `public-proof-intake-grumbus-2765-radial-transport` | Sums with a max in linear time, transport on trees, Chebyshev derivatives (its running sums helped shape the same test) | tested, failed |
| `public-proof-intake-grumbus-2800-positive-kernels` | When a cut off kernel stays positive, best monotone fit, stable rank | no |
| `public-proof-intake-grumbus-2835-guarded-fitting` | Dictionary fitting with a guard, leave one out error for radial fits | no |
| `public-proof-intake-grumbus-2870-sparse-coefficients` | Thresholding compared: plain top K wins | no |
| `public-proof-intake-grumbus-2905-recursive-mask` | Exact coverage of a self repeating stripe mask | no |
| `public-proof-intake-grumbus-2940-complex-step` | Complex step normals: ordinary analytic normals win | no |
| `public-proof-intake-grumbus-2975-idle-filter` | Skipping idle filter steps in closed form | no |
| `public-proof-intake-grumbus-3010-packed-rank` | Counting labels in a packed array | no |
| `public-proof-intake-grumbus-3045-tile-authoring` | Rhombus floor patterns with rules | no |
| `public-proof-intake-grumbus-3080-nystrom-guard` | A compression check that can mislead | no |
| `public-proof-intake-grumbus-3114-adaptive-radix` | Radix choice for sorting | no |
| `public-proof-intake-grumbus-3132-four-point` | Four point interpolation: ordinary monotone curves win | no |
| `public-proof-intake-grumbus-3155-rrr-blocks` | Compressed bitmaps with fast counts | no |

## Names of texts 0 to 176

- **0 to 4:** `anthropic-gln-deeper-body-intake/REPORT.md`, `anthropic-math-corpus-register/FOLLOWUP-COVERAGE.md`, `anthropic-math-corpus-register/RAW-DEC07-SIGNATURE-REVIEW.md`, `anthropic-math-corpus-register`, `gln-deeper-analysis-identities`
- **5 to 14:** `gln-source-intake-60`, `gln-source-intake-110`, `gln-source-intake-163`, `gln-source-intake-215`, `gln-source-intake-265`, `gln-source-intake-312`, `gln-source-intake-361`, `gln-source-intake-410`, `gln-source-intake-460`, `gln-source-intake-510`
- **15 to 88:** `…analytic-dual-error-50`, `…angular-kernel-50`, `…anisotropic-fourier-envelope-50`, `…base-evolution-residual-50`, `…block-mean-quantization-50`, `…concave-lut-envelope-50`, `…constraint-commutation-50`, `…continuous-residual-pruning-50`, `…correlated-tile-variance-50`, `…cyclic-fold-operator-50`, `…derivative-aware-spectrum-50`, `…diagonal-azimuth-quotient-50`, `…directional-50`, `…discrete-difference-tail-50`, `…feature-balanced-prefix-50`, `…fekete-parameter-sampling-50`, `…filtered-product-basis-50`, `…finite-polynomial-mask-50`, `…footprint-translation-overlap-50`, `…fourier-49`, `…gapped-projector-50`, `…gaussian-factor-covariance-50`, `…harmonic-strip-locality-50`, `…hinge-filter-50`, `…irregular-positive-tail-50`, `…known-mode-prediction-50`, `…laplace-44`, `…local-filter-updates-50`, `…local-positive-runoff-50`, `…log-polar-sector-detail-50`, `…matched-frame-residual-50`, `…material-covariance-geodesic-50`, `…min-envelope-filter-50`, `…modular-authored-coordinates-50`, `…moments-49`, `…moving-angular-nulls-50`, `…near-identity-power-50`, `…nearest-periodic-lattice-50`, `…one-sided-differences-50`, `…optical-54`, `…optical-tail-50`, `…paired-light-control-50`, `…parallel-pratt-gap-sort-50`, `…periodic-character-moments-50`, `…permuted-sample-variance-50`, `…planar-cosine-prefix-50`, `…polynomial-transport-49`, `…positive-count-states-50`, `…positive-directional-covariance-50`, `…positive-filter-tail-50`, `…positive-interpolation-50`, `…positive-operator-word-cache-50`, `…positive-rank-blocks-48`, `…quadratic-dense-output-50`, `…reciprocal-polynomial-50`, `…rigid-motion-residual-50`, `…rotation-commutator-50`, `…shared-cross-block-50`, `…shared-filtered-derivatives-50`, `…shared-parameter-product-49`, `…shared-quantization-phase-50`, `…signed-filter-moments-50`, `…spectral-49`, `…spectral-common-support-50`, `…spectral-cumulative-error-50`, `…spectral-residual-symmetry-50`, `…stable-two-tap-inverse-50`, `…stationary-projector-50`, `…tight-frame-filter-residual-50`, `…time-ordered-step-tail-50`, `…trace-normalized-direction-50`, `…transition-tail-integral-50`, `…weighted-residual-correction-50`, `…weighted-temporal-tail-50`
- **89 to 89:** `gln-technique-index`
- **90 to 126:** `…P2-STATUS.md`, `google-math-corpus-inventory`, `…anatomical-joint-feature-lifting-literature.md`, `…anisotropic-triangle-error`, `…block-logdet-pose-selection`, `…common-rgb-tile-subspace`, `…conservative-field-remap`, `…geometry-applicability-17.md`, `…guarded-proper-rotation`, `…hull-interior-filter`, `…interval-dft-zonotope`, `…metadata-survey`, `…metadata-survey/non-arxiv-screen-notes.md`, `…metadata-survey/survey-complete.md`, `…mirror-pair-block-solve`, `…p1-coverage-completion.md`, `…p2-source-screen-01.md`, `…p2-source-screen-02.md`, `…p2-source-screen-03.md`, `…p2-source-screen-04.md`, `…p2-source-screen-05.md`, `…p2-source-screen-06.md`, `…p2-source-screen-07.md`, `…p2-source-screen-08.md`, `…p2-source-screen-09.md`, `…p2-source-screen-10.md`, `…p2-source-screen-11.md`, `…p2-source-screen-12.md`, `…p2-source-screen-13.md`, `…p2-source-screen-14.md`, `…p2-source-screen-15.md`, `…p2-source-screen-16.md`, `…p2-source-screen-17.md`, `…p2-source-screen-18.md`, `…p2-source-screen-19.md`, `…p2-source-statements-20.md`, `…p2-source-statements-21.md`
- **127 to 140:** `…positive-directional-subframe`, `…progressive-triangle-sampling`, `…radial-diffraction-profile`, `…range-safe-bicubic`, `…raster-zernike-edge`, `…rpchol-landmark-selection`, `…simplex-gradient-recovery`, `…softened-ring-field`, `…squared-distance-variance-guard`, `…squared-distance-variance-guard/gpu-fixture`, `…tetra-shape-condition`, `…two-row-contact-projection`, `…variable-projection-rgb-profile`, `…weighted-sampler`
- **141 to 141:** `grh-lib-intake-46`
- **142 to 173:** `openai-body-intake-finite-092-360-379`, `openai-deep-body-intake-2026-12-30/REPORT.md`, `public-math-collections/openai-2026-12-25`, `…coverage-delta-001.md`, `…coverage-delta-002.md`, `…coverage-delta-003.md`, `…coverage-delta-004-addendum.md`, `…coverage-delta-004.md`, `…coverage-delta-005.md`, `…coverage-delta-006.md`, `…coverage-delta-007.md`, `…coverage-delta-008.md`, `…coverage-delta-009.md`, `…coverage-delta-010.md`, `…coverage-delta-011.md`, `…coverage-delta-012.md`, `…coverage-delta-013.md`, `…coverage-delta-014.md`, `…coverage-delta-015.md`, `…coverage-delta-016.md`, `…coverage-delta-017.md`, `…coverage-delta-018.md`, `…coverage-delta-019.md`, `…coverage-delta-020.md`, `…coverage-delta-021.md`, `…coverage-delta-022.md`, `…coverage-delta-023.md`, `…coverage-delta-024.md`, `…coverage-delta-025.md`, `…coverage-delta-026.md`, `…coverage-delta-027.md`, `…coverage-delta-028.md`
- **174 to 176:** `public-proof-intake-851`, `public-proof-intake-871`, `public-proof-intake-900`
