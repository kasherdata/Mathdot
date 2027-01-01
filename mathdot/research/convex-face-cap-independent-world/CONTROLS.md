# Additional native baseline controls

Old source-matched Mathdot edf98d6e8, no patched engine. `godot --headless --path . --script native_controls.gd`, zipped log SHA256 3e1f11f3a972369438c15ebc6732995d7bb58955d984d24277a54c5a24c357da after base64/gzip decoding. 239 queries across authored ring counts 16,17,32,64,128,256,257; these are authored, not instrumented actual selected full face sizes. Contact-array sink capacity1 vs32 nonempty truth agrees in all cases, all returned points finite, no nonempty separated cases. Not an instrumented completion marker or patch test.

| Type | Queries | Native overlap | Nonempty contacts |
|---|---:|---:|---:|
| parallel total | 105 | 63 |28 |
| ordinary dz=.05 |21|21|14|
| shallow dz=.19999|21|21|14|
| exact represented tangent dz=.2 |21|21|0|
| separated dz=.20001|21|0|0|
| separated dz=.3|21|0|0|
| tilt .005/.015/.03 radians, small shift |63|63|43|
| active margin .01 |21|21|14|
| lateral near |21|16|16|
| lateral outside |21|0|0|
| nonuniform query transform |4|4|4|
| reflected query transform |4|4|4|

The exact-tangent zero contacts are expected under source strict positive projection depth (boolean overlap still true): empty + intersect alone is NOT reason to generate contacts. Near-tangent, margin, tilt, reflection and nonuniform are distinct future refusal/validation controls; 20 tilted and 7 margin hit-empty cases are not diagnosed as first-16 cap loss. No general tilted-world claim. Active margin, unsupported transform and budget cases should stay unchanged under initial cap-only fallback. Native query sink output is not a substitute for per-invocation wrapper count/completed flag in source, as detailed in README. 
