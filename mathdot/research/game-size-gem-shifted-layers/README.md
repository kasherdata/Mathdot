# Cheap shifted inner layers for a clear gem — HOLD

**Measured CPU image witness**, not a native renderer or GPU timing. One original convex clear cut, IOR 2.42, opaque mounted backing, fixed virtual lighting, six training directions and four held-out directions, actual 16/32/64/128 screen-pixel diameter. Reference 64 internal paths, positive truncated residual; no protected or private game assets. At >64px AA uses one sample vs 4 subpixels at <=64px; comparisons within each row match sampling. Model clamps UV and uses bilinear LOD0; filtering, independent lighting, actual hardware and motion continuity not certified.

The ordinary glossy dielectric (metallic 0, tint fill .18, roughness-lobe parameter 1) was selected first against simple refraction, other gloss presets and training reference. Fit one global constant, one unshifted texture, two and three shifting layers using the surface entry position and one Snell direction. Runtime conceptual form = ordinary reflected environment × Fresnel + (1−Fresnel) × mean of shifted RGB16F textures, no internal facet tests. Fixed RGB16F payload 3,456/6,912/10,368 bytes respectively, excluding texture overhead/mips. One ordinary environment read plus 1/2/3 layer reads (2/3/4 total logical bilinear samplers). The actual CPU fit stores IEEE half precision and evaluates bilinear LOD0. Source is self-contained with prior reference.py; run python witness.py in an environment with numpy/scipy/Pillow.

| screen size | best ordinary display RGB RMS | constant mean | static | two shifted | three shifted |
|---:|---:|---:|---:|---:|---:|
|16|.112494|.110126|.103379|.103153|.100518|
|32|.116339|.117926|.113689|.112180|.110326|
|64|.117211|.122067|.120445|.119810|.118427|
|128|.121953|.133899|.133917|.135320|.134870|

The three-layer model improves this metric 10.65% at16 and 5.17% at32, but regresses 1.04% at64 and 10.59% at128; two-layer visually nearly identical in one shown view. Changed-environment adverse control: ordinary .083882/.081828/.082849/.080551 vs three layers .136172/.134581/.132717/.131502 by ascending size. No adaptation to true scene lights, no arbitrary-view extrapolation guarantee. Exact raw 20 rows and float16 arrays in out/, unzoomed sheet.jpg.

**Taste at literal game pixels:** 16px barely distinguishable. 32px appears more jewel-like than the ordinary gray disk in the single shown held-out pose, but the intentionally blurred fitted layers look cloudy/marbled rather than intricate faceted optics at64/128; visible reference sparkle missing. This is not a reliable material improvement under varied conditions. Keep ordinary material; no integration recommendation. A consciously stylized cloudy interior texture may be acceptable to an artist for fixed authored lighting; no reason to pay three layers here. Do not confuse numerical closeness with visual taste or claim actual game camera/gem dimensions verified in this public archive.

No PC, engine changes or native GPU tests. This is a negative cheap alternative to the independent exact-path investigation; a separately studied directional atlas may be useful.
