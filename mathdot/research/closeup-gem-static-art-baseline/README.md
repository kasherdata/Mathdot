# Fixed inspection-view gemstone texture — specialist authored art

**Measured CPU image witness, no native GPU or engine integration.** One original convex clear gemstone (IOR 2.42, 66 planes), fixed original synthetic gold mount and lighting. Literal 128/256px close-up plus 16/32/64 gameplay controls. Actual 256px comparison shows clear artwork-level benefit at canonical fixed view; not a free-orbit simulation. No protected or private assets.

The ordinary glossy dielectric and simple one-bend refraction were tuned first over three nearby training views (56px, angles −7,0,8 degrees); strongest opaque setting was metallic0, fill .24, rough/lobe1.0. Refraction best strength .65/tone1.0. Strong comparison includes an ordinary static authored sharply patterned radial texture: plausible graphic, but it reads like printed foil rather than internal optical reflections.

Bake 64 internal optical steps on an authored 240px sphere-diameter projection into a 256x256 map, storing internal radiance after entrance Fresnel reflection subtraction, divided by transmittance. Nearest valid border extends map outside observed silhouette for filter support only. Lower 128/64 maps average linear HDR before encoding. Exact payloads are RGB PNG (NOT an sRGB color texture); interpret UNORM using `linear_rgb=12*sample.rgb²`, encoded bilinear interpolation (not linear-light exact). Runtime conceptual cost one texture read plus live outer-reflection sampling, projective UV and Fresnel, no internal plane intersections. 64/128/256 RGBA8 device payload 16/64/256KiB; source RGB bytes 12/48/192KiB; no mip storage charged because current witness is LOD0. Hardware format/mips/cache/lighting untested.

For local rasterized surface point v, let canonical V=(cos67°cos.7, cos67°sin.7, sin67°), R=normalize(cross((0,0,1),V)), U=cross(V,R); F=1080/(2tan20°), D=sqrt((2F/240)^2+1). UV = ((F dot(v,R)/(D−dot(v,V))+128), (-F dot(v,U)/(D−dot(v,V))+128))/256. Bilinear clamp. Final color = entrance Fresnel*live reflected radiance + (1−Fresnel)*decoded internal color. CPU live reflection includes a modeled directional sky and spatial gold/cloth backing, not ordinary cube-only reflection. A native implementation must match that scene/backing provenance or accept material differences. Entire pre-baked final RGB one-read fixed illustration is a narrower possible art route, NOT measured here. No arbitrary hidden detail, no reconstruction claim.

| size / view | best ordinary display RGB RMS | authored texture | bake64 | bake128 | bake256 |
|---|---:|---:|---:|---:|---:|
| 16px anchor | .08870 | .20778 | .06241 | .06301 | .06044 |
| 32px anchor | .09873 | .21576 | .06580 | .06662 | .07315 |
| 64px anchor | .10303 | .22246 | .06781 | .06724 | .07002 |
| 128px anchor | .11140 | .23170 | .07934 | .07468 | .07794 |
| 256px anchor | .11098 | .23110 | .06984 | .05611 | .04723 |
| 256px +6° | .10945 | .23118 | .09484 | .09844 | .10407 |
| 256px +18° | .11812 | .23447 | .13536 | .14024 | .14447 |
| 128px +18° | .11942 | .23410 | .13823 | .14377 | .14797 |
| 128px +34° | .11354 | .24866 | .13878 | .14339 | .14724 |
| 256px +6°, changed light | .09779 | .25007 | — | .10332 | .10694 |

Reference 64 steps not exact: mean linear conservative residual upper bound about .023–.058 across rows, rare per-subpixel upper limits ~6–7; finite model and source view specificity. All methods within each row share matched sampling; AA4 below128, AA1 at128+. Baked source itself same conditional model (not held-out camera at canonical anchor). Held-out angle and changed light controls are decisive; no interpolation guarantee, no inference that arbitrary ±6° passes. Use only exact authored camera and matched lighting, refuse any changed scene/environment unless separately validated. Actual camera/world units normalized for original virtual gemstone.

**Taste literally 1:1:** at256 the 256 bake convincingly looks like a faceted jewel, unlike plain gray ordinary and amber simple refraction. At128 the same contrast is clear. Bake128 good but noticeably softer at256. At18° internal pattern is visibly stale, even if jewel-like by itself. Authored sharp radial texture looks printed/foil-like. At16 the texture is nearly a speckle; 32–64 fixed view is prettier but not enough to justify dynamic use. Candidate is ordinary pre-baked art with projective lookup, not new rendering math. No direct implementation, no PC or GPU. Native author fixture only for verified fixed inspection view if desired.

Actual unzoomed sheets: out/close.jpg (256px anchor and +18°), out/small.jpg (16/32/64/128 anchor and 128 +18°). Raw results.json with fifteen rows and texture maps archived. Source-first reference.py/witness.py; run python witness.py with numpy/scipy/Pillow. No further heavy reruns planned.
