# Porous diffuse materials: preintegrate multiple-scattering residual

**HOLD, authored material only.** Distinct from a coating over a solid surface.
This targets unresolved dilute Lambertian grains, a possible appearance cue on
dry chalk, dust, matte clay or porous sandstone. Actual material calibration
must establish suitability; no blanket substitution in the renderer.

Primary sources: [d'Eon 2021, CGF 40(4), DOI 10.1111/cgf.14348](https://doi.org/10.1111/cgf.14348);
[author paper](https://d1qx31qr3h6wln.cloudfront.net/publications/lambertsphereBRDF.pdf#page=4),
sections 2–3, equations 1,17–18,27–48, accessed via indexed text. Root checked
Eq29, Eq46, phase/mode structure and fitted constants using the primary paper
text. 2024 [VMF Diffuse](https://doi.org/10.1111/cgf.15149) unifies smooth and
porous behavior, but only abstract was reviewed; no formula from that paper
tested. Existing Godot Burley baseline taken from Mathdot's pinned shader
blob 249de218a977bc1e133ed1afed364803cd175cb7 L238–248. Ordinary qualitative
Oren–Nayar [DOI 10.1145/192161.192213](https://doi.org/10.1145/192161.192213)
included, plus Lambert. No frontier proof increment.

## Test (calculated)
Approximate 2021 full Lambert-sphere BRDF, not measured material or unbiased
physical ground truth, separates exact single scattering and two approximate
multiple-scattering coefficients. Store those two symmetric residual
coefficients per fixed albedo in a small 2D table indexed by both cosines.
At runtime use exact single scattering plus interpolated residual and cos(phi).
This is ordinary preintegration, not new mathematics. Compare fitted ordinary
diffuse at 64px with angular train 0/60/120 and heldouts 30/90/150. Fit scale
and roughness on training views; 4,842 lit heldout pixels per albedo.
Albedos .15/.45/.75: display proxy RMS:
- Lambert 13.08/14.83/12.81
- fitted Burley 10.67/11.00/9.66
- fitted qualitative Oren–Nayar 5.67/5.07/4.69
- published fast approximation 1.58/1.49/1.09

4×4 subpixel integration at 16/32/64px, 39,420 calculated pixel samples.
16² RG32F table (2 KiB raw payload per fixed albedo, no mip/metadata): root
explicitly rounded every coefficient to binary32, interpolation still
binary64, RMS .02665–.05573 display codes, global max .79189.
32² double table RMS about .012–.023, worst .397. These figures measure
agreement with the approximate target, not fidelity to reality or visible
native footage; no comparison of GPU costs.

**Independent additional energy warning:** 128×128 directional hemisphere
quadrature at six incident cosines × six albedos; root reproduced analytic
fast overshoot at albedo .95 grazing=1.21170, .99=1.26503, white=1.27863.
The 16² float32 coefficient table ALSO exceeds 1 at .95/.99/1, maxima
1.00201/1.01171/1.01267; evaluated only at .15/.45/.75 its maxima were
.23149/.62208/.89758, all <1 in this grid. Computed reciprocity difference
under 4.5e-16 in tested double interpolation. Discrete directional quadrature
is neither an energy certificate nor a full angular sampling guarantee.
Reject unrestricted fast or LUT model. No extrapolation to white or grazing
quality guarantee; no engine/default changes.

## Next gate
Physical reference first: independently simulate dilute randomly placed
Lambertian spheres or measured porous material, calibrated roughness/albedo
with heldout angles, actual gameplay dimensions and cutscene close-ups.
Use fitted ordinary rough diffuse/normal maps and full modern VMF baseline
if available. Only if physically and visibly better, test GPU cost and
positive/reciprocal/energy-conserving implementation, including full grazing
and intermediate albedos. No shader until those gates.
