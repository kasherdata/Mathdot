# Porous diffuse: independent stochastic transport reference

**HOLD for a calibrated porous material (not generic PBR).** Follow-up to
[initial residual lookup](../porous-diffuse-lambert-sphere/README.md).
The initial numbers used a text-transcribed mathematical approximation; this
study explicitly supersedes those values for future candidate decisions.
No engine or real scene implementation.

## Independent source and method
[d'Eon 2021, CGF DOI 10.1111/cgf.14348](https://doi.org/10.1111/cgf.14348),
[author PDF](https://d1qx31qr3h6wln.cloudfront.net/publications/lambertsphereBRDF.pdf#page=4)
Eq1,6,17,20, characteristic functions after Eq23, Eq27–35,36–45,46,48;
[arXiv v1](https://arxiv.org/html/2103.01618) uses a different albedo mapping,
so do not mix versions. A mathematical transcription ambiguity was revealed
by comparison with independent quadrature: old text Eq28–30 fitted H1 differs
from numerically solved Eq20 by roughly7–9.6%. No claim of author/paper error.
The cos(phi) coefficient in the first Fourier mode can be derived directly:
for phase polynomial p(-d), d=uv+S cos(phi), its cross term is 2uvS;
cos(phi) coefficient S(64+45uv)/(192*pi) instead of the apparent /384
in text-extracted Eq34. The normalization in Eq33 and expansion both imply
consistent doubling of first-order transfer and its single-scattering
subtraction. Use this independently derived expression with numerically
solved H0/H1 (512 midpoint nodes, fixed-point tolerance1e-13; 256-node check).
A secondary author implementation check (public GPL Mitsuba, blob
d19fac1f4c4934111021136a2d001b129613bb26 L62–67,91–97,105–116) corroborates
exponent grouping and Fourier factors. No GPL code copied or ported; the
primary candidate uses independent numerical quadrature and algebra.
Final-published Eq46 albedo mapping, not arXiv alternative.

Transport estimator directly simulates independent exponential flights
through a semi-infinite homogeneous medium; each Lambert-sphere collision
contributes to each fixed-angle output using its phase density times survival
probability, divided by outgoing cosine to convert flux density to BRDF.
Analog absorption and actual photon escapes independently estimate
hemispherical reflected energy. Independent histories per incidence/albedo;
one-scattering analytic expectation and cross-row reciprocity control.
Weights are accumulated before roulette; no clipping/terminated histories
except physical absorption/escape. A fail-closed collision cap was never
reached. This is exact stochastic *model* sampling, not real stone data.

## Actual calculated reference test
1,080,000 histories (9 strata×120,000), 81 directional means and per-history
standard errors; 9 energy checks, 27 reciprocity comparisons. Phase integral
.999999999948, mean -0.444444444341 (exact -4/9); sampled -0.44316156
±0.00094197 SE. Exact first-scatter analytic max2.10 SE, reciprocity max1.98
SE. Corrected numeric H solution and table tested against these stochastic
estimates. 256→512 H values over test cosines differ ≤2.38e-6 (H0) and
≤9.76e-7 (H1). The old transcribed model failed 17/1/2 of27 directional
comparisons beyond4 SE by albedo and is superseded; numerical H without
consistent Fourier normalization was not sufficient.

For controlled bond albedo .15/.45/.75, corrected 16² RG32F (2 KiB per fixed
albedo) residual LUT plus exact single scatter:
- All81 directional estimates within4 estimated standard errors. Max
  standardized errors2.854/3.217/2.939.
- Modeled sRGB comparison RMS .16014/.18956/.24020 codes, worst .44965/.53176/.67521.
- Ordinary models refit to independent MC training incidence cosines .15,.85;
  heldout .5 with9 angles per material: fitted Oren–Nayar RMS10.92394/9.09156/7.10847,
  candidate .18994/.24333/.34783. Scalar exposure/shape fit, not actual game images.
- Nine hemispherical comparisons below1 and within3.15 SE of analog escape
  (worst k=.75,mu=.15: MC.855042±.001016, table.851849). This is finite
  quadrature/MC evidence, not energy certification.
The previously reported high-albedo overshoot for the text-transcribed
fast and table variants remains a reason not to extrapolate. This corrected
study has not tested unrestricted white or grazing and does not certify them.

This qualifies the small lookup as a useful research candidate **under the
homogeneous dilute Lambertian-sphere model at sampled angles/albedos**;
real material may have connected grains, correlated microgeometry,
dielectric surface layers or non-Lambert scattering. Next gate is licensed
measured reflectance or actual independent granular geometry, ordinary
modern VMF and rough normal-mapped PBR comparisons at gameplay size, energy
and GPU cost/quality. No native screenshots, measured game image, novel
proof or real-time claim. Reproduce: node physical-reference.mjs > result.json.
