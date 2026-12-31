# Isotropic slab ordinary-first CPU comparison — no new BRDF

Run `node slab_preflight.mjs` and compare `slab_preflight.json`. Deterministic JS CPU model only, no actual image, source engine build, GPU or timing claim. Uses the source-verified measured **reduced scattering** and absorption coefficients from the preceding proposal, mm⁻¹. Treat scattering as isotropic g=0, boundaries index-matched, homogeneous infinite lateral slab. Cannot claim actual mineral interface, side leakage, heterogeneous veining, caustics, nor measured transmission. Outgoing view sample μ≈.99759; illumination requested μ=.95/.68/.35 but actual 24-node quadrature nodes .94321/.65752/.34248 (exact receipt). Unit incoming beam intensity, multiply outgoing radiance normalized to unit incident surface flux by source μ. Independent reference is positive angular Gauss quadrature, thin first-scattering layer, repeated adding/doubling with multiple internal scatter; not native shader.

The thin reflection term integrates one scattering exactly, transmission term midpoint approximates it; repeated doubling accounts multiple scattering with numerical refinement. Fixed 24 angular nodes, thin-step halving difference ≤4.093e−6 outgoing radiance. Diffuse integrated 16→32-node angular + thickness refinement max1.531e−5, sampled total reflected+transmitted energy ≤.996831. This is convergence evidence, not rigorous error bound. At .8mm normal-aligned light R/B transmitted view radiance ratio .943; at12mm 3.534. This demonstrates a physically motivated varying hue in a bulk-only model, not aesthetic significance in a game.

## Strong ordinary controls, existing piece, no new method

Native generic non-skin SSS Gaussian shadow-depth transmission shape, exact authored z=d/μ supplied, no shadow-map noise advantage. Native fixed tint/depth calibrated at one known 3mm thickness and first light (shared effective length 1/geomean of diffusion κ, color anchored). Optimistic second control fits native depth/boost/RGB over all available thicknesses of first light. Native static per-thickness RGB texture fits exact first-light values and freezes on held-out two angles. Source values are not retuned per frame.

**Important:** optimistic Gaussian depth selected from all first-light thicknesses needs some texture values up to 51.2 if static color separately calibrated (not a valid normalized texture). Thus include broad depth L=20mm (native material depth 8.25L=.165m) with static RGB texture max .36851, physically representable in 0..1. This ordinary strong control is predeclared specialist quality option. No-exp texture is asymptotic depth control, not a hardware proposal. No measured real shadow/texture precision.

Existing leaf piece exact two-flux math with K=σa, S=σs'/2 (declared approximation, not uniquely derived angular closure), κ=√(K(K+2S)), pile=R∞=S/(K+S+κ), clear=e^(−κ·1mm). Native piece uses only authored normal thickness; positive controls give it exact geometric ray thickness, even though actual custom light does not automatically expose native shadow-depth travel distance. Model uses transmitted T×incidence/π; separate first-light anchor RGB factors (near 1, some >1; these are optimistic fit scalars, not certified whole-material energy). This is the current merged Mathdot piece, not a new shader. 

| Two held-out light-angle RMS absolute radiance | Error |
| --- | ---: |
| Native one-point anchor | .00970745 |
| Optimistically fit native Gaussian across first-light thicknesses | .00837960 |
| Native static RGB texture, broad depth20mm, max texture ≤.369 | **.00525983** |
| Native static no-exponent control | .00662957 |
| Existing leaf normal depth, one-point anchor | .01311741 |
| Existing leaf exact-ray depth, one-point anchor (optimistic) | .00589149 |
| Existing leaf exact-ray depth, static texture fit (optimistic) | .00711742 |

The ordinary authored texture control wins this modest angle-holdout model at same practical game material capabilities; existing leaf one-point fit chromaticity RMS .0406 for exact path vs native fixed tint .1001, but that does not defeat strong static authored control or prove visible improvement. The overly broad native all-thickness Gaussian fit and texture color can be tuned without changing engine. Need actual image before any aesthetic judgment. No new method on these results; await actual independent Rig source reference, only if available; if actual strong ordinary is visibly adequate HOLD. No PC or production source changes.
