# Separate native dense checker negative control

Exact original native GPU 58a5e50 actual Radeon run exited1, only failed checker unresolved coarse impossibility positive because fixed96×96 raster sampled original 64×64 checker at many bilinear threshold equalities; actual base .7777778, coarse constant1.0. This is a legitimate sampling-lattice effect for inclusive alpha≥.5, not evidence that continuous checker coverage .5 is wrong. Original exact probe/manifest/results untouched. Other original checks passed, actual moderate authored rows12 box MAE .09275535→filtered .01029008 (88.9% decrease), native box .09281865. No moderate refit/retest changes.

Run separate checker_dense.gd on same actual Forward+ Vulkan nonheadless editor/isolated folder:
```powershell
& $editor --path <folder> --rendering-method forward_plus --rendering-driver vulkan --script res://checker_dense.gd
```

Uses exact original manifest checker base (verifies all4096 parity codes) and filtered chain (verifies all coarse codes128), actual native ImageTexture RGBA8, same spatial UV geometry, native hard scissor≥.5, no AA. Two fixed raster sizes128 and192 (2 and3 samples per authored texel axis), three exact dyadic UV phases (0,0), (+1/1024,+1/1024), (-1/1024,+1/1024). Independent closed bilinear formula alpha=.5±.5(1−2fx)(1−2fy) predicts exactly half visible at each grid/phase; smallest analytical distance from threshold .02170139 (all >.007), so no ties or ambiguity. Actual native base coverage must be exactly .5 and every pixel match, actual exact stored coarse LOD5 all1, same previous >.4 impossible-coverage-error gate. Separate actual uniform code127/128 texture bracket proves hard all-or-none threshold. No threshold widening; no adaptive phase tuning, no coarse fit change. Preserve prior failure and all new logs. This is only a checker negative-control correction with known sampling phases, not production temporal quality or GPU speed.
