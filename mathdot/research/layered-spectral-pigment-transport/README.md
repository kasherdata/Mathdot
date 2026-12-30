# Authored layered dielectric pigment transport — research only

## Decision

Promising optional **spectrally authored** material, not an engine change; no PC, GPU timing, actual character, human tissue measurement, or photorealism certification. Use synthetic neutral plane layers, not real persons, real tissue parameters or medical predictions. No claim to reconstruct any spectrum from RGB. Strong spectral reference is independent Monte Carlo transport through the same explicit model (subject to finite sampling). This is distinct from RGB curved-tissue diffusion, enamel and pores: pigmentation is absorption along multiple scattering paths with *joint* layer path lengths. Surface roughness and curvature remain outside this experiment.

### Why spectral rendering matters

The illustrative chromophores and lights are authored curves. Two nonnegative LED mixtures can produce matching white-observer XYZ to 2.24e-16 yet differ in reflected XYZ (mean 26%, maximum 31.65% for tested pigment states). RGB white-calibrated multiplication therefore cannot distinguish them; its general error averaged 9.12% and reached 36.61%. This is metamerism, not a native renderer defect. Ordinary RGB materials/lights stay ordinary RGB.

### Transport model and reproducibility

Top smooth dielectric eta 1.4, layers .08 and 1.6 mm, bottom absorbing. Fixed phase g=.85,.8, illustrative scattering coefficients 28 and 18 times (lambda/550)^-1.2 per mm. Melanin-like power law and deoxy/oxy-like Gaussian peaks are synthetic shapes; coefficient controls are artistic numbers, not concentrations. Transport records each layer's length L and scattering count K. Absorption is evaluated afterward as exp(-a dot L). With wavelength-dependent scattering, the path likelihood factor (up to common factors) is exp(sum(K log sigma - L sigma)). Balanced mixture MIS over five wavelength anchors 400,475,550,625,700 gives weights proportional to p_lambda/sum_j p_j times the boundary throughput and Beer term. Same geometry, phase, IOR and support are required. This reuses paths without falsely assuming equal scattering at all wavelengths. Independent direct path samples on seven wavelengths and three pigment states confirm typical integrated deviations ~0.02–2%; dark 405 nm can reach ~3.7% energy and ~10.9% angular deviations. Monitor effective sample size; no unresolved paths in these runs, but peak scattering weight 687 at 430 nm. Reference is finite Monte Carlo, not exact continuum.

Approximate XYZ curves and light normalization are shared across comparisons. Full reference evaluates wavelengths 400–700 at 5 nm. Held-out spectral test: 32 material states, six exit angle bins, nine lights. Sixteen uniformly spaced spectral knots average ~1.12% XYZ relative error, max5.14%; adapting knots on only broad training lights made narrow heldout worse, so no adaptive default. Positive basis oracle (knows full heldout spectrum) NMF6 .725%, NMF12 .363%; signed PCA12 .052%, but not automatically a physically positive runtime representation.

## Compact layer lookup and certificates

At fixed wavelength/angle, finite path sum F(a,b)=sum_i W_i exp(-a L_i - b D_i). Positive F. Normalize against F0. Then g=log(F/F0), gradient = negative tilted mean lengths; Hessian = covariance of lengths, PSD. Thus max of the four vertex tangents <= g <= bilinear blend of vertex values. Pack half log value, two partial derivatives, mixed covariance at each grid vertex. Bicubic Hermite, clamped to that enclosure; propagate half packing error by e=(u*abs(q)+2^-25)/(1-u). The bounds refer to real arithmetic of represented data, not untested hardware rounding. No clamp to an invented material spectrum.

1,536 heldout absorption lookups:
- 4x4 mean L2 relative=.4597%, 6x6=.0838%, 8x8=.0306%, 12x12=.0247%.
- Equal-byte direct 16x16 unquantized log interpolation compared with 8x8 half Hermite averages .241%, max .842%; independence-of-layer-marginals baseline means 18.14%, max77.36% (joint path-length correlation matters).
- 8x8 certifies 1,147/1,536 at 2% width, 12x12 1,510; no observed interval violations.
- 516 bytes per 8x8 wavelength/angle tile including F0.

Combined spectral pipeline at fixed mu=.7 incidence, six exit angle bins, 32 heldout pigments × nine lights = 1,728 XYZ queries:
- 16 uniform knots, 49,536 bytes: full reference mean1.0917%, max5.237%; squared-free XYZ norm dimensionless relative errors. Absorption lookup component only mean .0180%, max .1145%.
- 31 uniform knots, 95,976 bytes: mean .26097%, max1.39291%; absorption component only .01643%, max .1043%. The 31 knots are 10nm spacing, versus full reference 5nm.
- Nonnegative CIE/light/piecewise-linear weights propagate channel intervals; 2% XYZ norm certificate accepts 1676/1728 and 1673/1728, respectively, zero observed interval violations or false accepts **against exact knot model only**. Between-knot spectral error above separate.

Additional curvature test uses finite path terms f_i(lambda)=C_i exp(ell_i(lambda)). f_i''=f_i[(ell_i')^2+ell_i'']; analytic endpoint and Gaussian stationary extrema bound ell and derivatives, positive sum yields M2; piecewise-linear error <= M2/2 (lambda-left)(right-lambda). Derivative extrema account for scattering count and path length; see curvature.py. Quarter/mid/quarter probes, three pigments, four bins. 20nm accepts22/540, 10nm400/1080, 5nm1798/2160 at criterion of script; zero observed false accepts/violations. Average relative interpolation deviation 2.17%, .86%, .215%, respectively; interval often conservative. This is offline refinement information, not cheap runtime per-path certification. Neither bound covers MC sampling variance or arbitrary wavelengths beyond the authored model.

## Lower-cost positive shape basis — conditional

Direct 3x3x3 log spectral grid ~19,764 bytes gave 12.70% mean heldout XYZ; full 5x5x5 direct grid ~91.5KB gave 3.40%. Positive NMF8 with ordinary coefficient-grid log interpolation gave 6.96% mean, max42%; reject that naive variant. Separate total positive spectral amplitude from normalized spectral shape. Log-amplitude is convex in the three affine coefficients (melanin-like, oxy-like, deoxy-like); store first gradients and log-amplitude at 5^3 vertices. Add weighted one-axis Hermite corrections to trilinear interpolation, clamp to the convex interval. Trilinear positive shape coefficients are renormalized to sum one, then multiplied by amplitude. Dot products against known positive light/XYZ basis integrals provide XYZ without reconstructing an entire spectrum.

64 heldout materials × six exit bins:
- Amplitude Hermite mean-relative L2 .133% vs log-trilinear 2.58%. 238/384 width-admitted at5%, no observed interval failures.
- K8 total 18,976 bytes, meanXYZ1.519%, max11.70%, chromatic mean .00495. K6 15,732 bytes, mean1.559%, max16.85%; K12 25,464 bytes, mean1.457%, max11.21%. K8 oracle exact amplitude gives 1.533% mean, confirming shape now limits quality. The amplitude interval is not a color certificate; positivity alone does not certify accuracy.
- Runtime proxy K8 requires eight material-grid corners, packed coefficient/log-amplitude/gradient fetches and known light-basis contraction; direct tier needs 16/31 four-corner spectral tile lookups plus quadrature, potentially much higher. No device timing. For known broad spectral illumination, consider K8 as a candidate after heldout validation, not universal or automatic. Narrow/unsupported spectra fall back to direct 31 or full spectral integration. Compare actual shader cache/memory, angular atlas growth and GPU quality before implementation; one can instead bake fixed material/light response offline.

## Local pigments and changing angle: meaningful negative controls

Localized pigment has exact sinusoidal path integration on each segment: integral cos(k x) ds = ell sinc(k dx/2) cos(k xmid). Lateral path integral bound uses endpoint-maximum radius and layer length, plus exit displacement when using exit-local pigment. Positive transport bound uses |exp(-A)-exp(-B)|<=exp(-Amin) min(1, |A-B|). 2,304 entry/exit queries over pigment amplitudes/frequencies and phases, 327 admitted at5%, zero observed bound failures/false accepts. Entry-local mean5.44%, max40.16%; exit-local mean4.58%, max95.81%; uniform-average pigment mean15.25%, max109.19%. Do not assume highly localized pigment is representable by one local lookup. Preserve actual path correlation or refuse; blanket use may look wrong. Synthetic stripe visual in local-pigment.svg.

Independent MIS incidence test at mu=.25,.7,.95, three pigment states, six exit bins, seven lights: even with oracle total amplitude, borrowing .7 spectral shape yields .25 mean3.38%, max30.92% and .95 mean2.44%, max11.92%; borrowing complete response yields means18.37%,4.60%, maxima33.82%,19.67%. Hence angular response needs its own authored atlas/transport model, not fixed atlas plus Fresnel scaling. No roughness modeled: smooth top surface delta reflection is separate; full dielectric entry/exit and rough surface highlight must be treated consistently to avoid double-counting energy. Curvature, thickness, phase, eta, arbitrary pigment distribution, oblique/rough surface, and actual skin geometry not certified.

## Primary references (conceptual links, no engine copying)

- Jacques, 2013, optical properties of biological tissues review: https://pubmed.ncbi.nlm.nih.gov/23666068/
- Donner/Jensen, spectral BSSRDF (2006): https://graphics.ucsd.edu/~henrik/papers/skin_bssrdf/
- Donner et al., layered heterogeneous spectral skin: https://www.cs.columbia.edu/cg/hskin/
- Wyman/Sloan/Shirley, approximate CIE curves (2013): https://www.jcgt.org/published/0002/02/01/
- Veach/Guibas, balance multiple importance sampling.
These establish optical motivation and reference mathematical tools; synthetic parameter curves, positive lookup and bounds here are independent experiments.

## Run

Python3 with NumPy, SciPy and Pillow. Run scripts from this directory, e.g. OPENBLAS_NUM_THREADS=1 python model.py, then spectral.py, pigment_lut.py, basis_grid.py, basis_amp.py, pipeline.py, local_pigment.py, curvature.py, angles.py. Each model run regenerates synthetic paths; use source seeds and scripts for exact intent. Published logs and SVGs accompany sources. Some scripts recompute models or train bases; not frame-time work. No generated private assets, no changes to render engine, shared board, ledger or main. 
