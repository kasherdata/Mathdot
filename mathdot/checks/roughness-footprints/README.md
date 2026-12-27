# Exact normal-map footprints for roughness mipmaps

This review is based on official Godot 4.8 and Mathdot b9468885924495e68178aa0a6db6cafec8b53f2d. It fixes an existing texture-import option, not the BRDF or runtime renderer.

## Verified defect

The inclusive summed-area table code skips source row and column zero when the far endpoint is zero. Unequal normal/roughness texture sizes can also truncate the source footprint to zero area. Real official Godot 4.8 headless editor import of synthetic PNGs demonstrated: uniform normal 4x4, constant roughness 8x8 (red 51/255): mip 1 red values 114 along the first row and column instead of 51. A 1x1 normal also incorrectly altered the final 1x1 roughness mip. Equal-sized ordinary aligned inputs held constant.

## Derivation

[Franklin C. Crow, Summed-Area Tables for Texture Mapping, SIGGRAPH 1984, 18(3), 207–212](https://citeseerx.ist.psu.edu/document?doi=c769616122353ff8f9444ac708cea22fc4032685&repid=rep1&type=pdf), DOI 10.1145/800031.808600, describes rectangle sums and interpolating fractional corners. The specific adaptation here is an exact piecewise-constant, conservative footprint integration: represent source coordinates for destination index x by integer endpoints x*N and (x+1)*N in units of 1/D source texel. Divide the interval into at most three equal-weight spans. The cross product integrates at most nine rectangle sums, weighted by integer overlap numerators. Normalize by Nw*Nh; implicit zero prefixes preserve the existing global SAT allocation. Whole-cell aligned footprints take a four-prefix fast path. 64-bit boundaries are safe for Image's per-axis maximum. This is an application of known area integration, not a new mathematical theorem.

## Evidence and limits

Standalone direct-overlap oracle (oracle.cpp): 2,200 randomized dimension pairs, 4,869,525 texels; max vector error 3.91e-13, roughness difference 6.36e-13, mean conservation error 9.65e-14. Naive bilinear prefix interpolation is also accurate on typical footprints, but tiny fractional footprints amplify subtraction error to 3.82e-7; exact-overlap split was below 4.6e-14 in those tests. Deliberately mismatched synthetic legacy cases are not a representative production frequency. Standalone test timings are not native rendering benchmarks.

The new three native tests use synthetic data only: flat normals under unequal/one-wide and aligned dimensions, direct overlap reference for 72 dimension pairs, and integer endpoint/weight invariants through Image's maximum axis size. Both candidate source files passed C++17 syntax checks against the exact base headers. Native candidate build, native test execution, importer parity and full regression tests remain pending. The existing normal decoding, roughness variance equation, and unrelated channels are unchanged. This fixes the importer only when its existing roughness filtering option is used. No GPU performance claim, shader integration, or change to rendering defaults.
