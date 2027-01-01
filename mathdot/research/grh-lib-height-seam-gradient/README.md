# GRH Lib cutoff normalization height blending seam guard
8 dedicated source paths,1885 selected lines, proposed174/495 at pin72fead102f663d5c7a407964a13dc0cf9d977207. Independent ordinary heightfield blend H=(1−s)H0+sH1, gradient has extra (H1−H0)∇s. Cubic smoothstep max derivative1.5/W. Calculated δ=1mm flat mismatch, W=2cm gives artificial .075 slope/4.289° normal tilt; W=10cm .015/.859°, 1° budget requires W≥85.94mm. Quintic C2 max1.875/W doesn't cure offset. Arbitrary slopes only derivative bound, not angle; normalize only unintended offsets. Ordinary common-height alignment/surface-gradient normals/baked seams stronger. HOLD authoring/check rule, no native feature or GPU benchmark.
Paths grh/src/Lib/:
```
Adelic/TraceFormula/Stretch.lean|f22c190e499ca83468924519425983468a1f5080|1–111,38–67,68–110
Adelic/TraceFormula/LineCount.lean|13a7afedaee91d87d7163bcda653bff869b1432c|1–327,105–158,181–256,257–327
Adelic/Reduction/FiniteVolume.lean|169879223feae33dada369557533cc73e9a8adf6|1–330,68–154,155–215,220–330
Adelic/Reduction/MinkowskiTheorems.lean|0a5acfe9332540d14d91f7c5216fedf9627c04d1|1–330,83–136,184–241,244–287,288–330
Adelic/QuotientMeasure/Basic.lean|2ee194acf37acc1652aa2215d32d36d6c2990268|1–330,70–103,185–267,279–291,324–330
Adelic/QuotientMeasure/MovingTheQuotient.lean|279feae087454a92935df792419f6004d30e6bab|1–97,29–84
SiegelWeil/OneVector/SemilocalDensityBounds.lean|a1a227b7960d6f4e5d18d4f3641bb2daad5c0d5a|1–180,103–164,165–180
SiegelWeil/OneVector/StandardQuadrics.lean|2e8faf79e50ef1e7734f232ba353699adcbcbeda|1–180,47–92,98–142,143–180
```
