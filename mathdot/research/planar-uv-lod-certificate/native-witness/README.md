# Native planar UV LOD witness (RESEARCH ONLY)

2026-12-28 UTC native editor SHA `629772FB512CA8C6A3945F1D24A078A7AC3A02653009DF0CEABA65BF8A6F5B43` headless actual `ImporterMesh.generate_lods(60.,0.,[])`, five synthetic 33×33 planar grid families, 1089 vertices and 2048 original triangles each. The four generated LODs contain 1024/512/256/128 triangles, identical index lists/hash and LOD sizes across all five families despite different interior UVs. All 20 outputs validated by reviewed numerical planar rectangle tiling/overlap+coverage overlay analyzer. This is actual native generated LOD geometry, not rendered material or real-game screen-space calibration.

Max texel displacement at hypothetical 1024² texture:

| family | 1024 triangles | 512 | 256 | 128 |
|---|---:|---:|---:|---:|
| affine | <1e-11 | <1e-11 | <1e-11 | <1e-11 |
| localized warp | 7.327 | 21.645 | 34.623 | 63.011 |
| smooth wave | 2.640 | 5.168 | 10.073 | 53.050 |
| high frequency | 17.559 | 26.550 | 32.781 | 28.542 |
| diagonal | 1.155 | 3.069 | 6.207 | 39.707 |

Diagonal first LOD vertex-only max .866 would falsely pass a 1-texel criterion; overlay1.155 fails. The analyzer uses floating numerical intersection on validated simple planar charts; not general exact predicate or 3D mesh proof. Texture scale hypothetical; no visual shimmer/LOD threshold guarantee. Root independent synthetic research rerun identical (200 charts, 3200 overlays, 102400 samples no max-bound misses) and 20 actual native outputs. Native default unchanged; a UV-weighted opt-in or local LOD guard needs real GPU/material and texture-seam/LOD/workload gates. Reproduce native_dump.gd on headless editor, then parent `audit_native.mjs native_lod_dump.json`. Dumps entirely synthetic.
