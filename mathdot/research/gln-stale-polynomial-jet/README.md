# GLn round28 — local polynomial approximation validity
12 distinct source modules, 845 selected lines; canonical 4252 unchanged. Source screened, not verified proofs. **HOLD QA only.**

GridInterpolation L23–40 exact polynomial coefficient re-centering by binomial translation; source residual bound is local and p-adic under its own hypotheses. Translating an already truncated real Taylor polynomial doesn't regain discarded higher derivatives. Calculated 0.02m amplitude, 0.2m wavelength sinusoidal heightfield, interval length .047746m (phase1.5), 10001 samples: normal angular error stale Taylor cubic RMS2.34085°, max7.03565°, ordinary cubic Hermite with f,f' at two endpoints (four scalar quantities) RMS.394044°, max.639475°. Midspan shift alone stale error .38571° at that position, same final7.03565°. Recompute exact local jet midspan instead reduces final2.01668°, not universal. Analytic derivative exact; ordinary Hermite/analytic derivatives stronger. Keep validity region and refresh source coefficients. No native or visual performance claim.

Source pin constantterm/gln 9924a353b78b2920c20fdf585ae0e302d6206451; prefix GaussianModel/SteinbergRankThree/. All distinct against canonical/explicit prior screens.

| Path | Blob | Lines |
|---|---|---|
| Coordinates/Algebraic/UpperBound/PolynomialApproximation.lean | 6d7a9d6e2a892e11072ec4b551d3329682993a07 | 1–120 |
| Coordinates/ManySolutions/NearbyPoints/RescaledBoxes.lean | 8f360b491b7b1128ad40024e8c6142f1c15ffacf | 1–120 |
| Coordinates/Values/InterpolationCost.lean | 8511c158bd59d9fa31c80b21cf11cc9dfe9bf48f | 1–48 |
| Descent/Flat/Jets/Relations/KernelApproximation.lean | 5d757e851a6fd9c64059401dcf8d2c75ba8870ef | 1–49 |
| Descent/Tower/Construction/Existence/Sections/Mass/ConvolutionBound.lean | e06ef76eeafd5a4af8ed23813c28a631693e065a | 1–40 |
| Frames/Degrees/MixtureBounds/MixtureApproximation.lean | e78856e858b843034ad15f7e41cf796d08f17809 | 1–113 |
| Frames/Degrees/SingleScaleInequalities.lean | edeb863386481e0da92372c8c1d6dd1cb56952d6 | 1–32 |
| Frames/PolynomialGrowth/SmallVariation.lean | ac555a914f18e260eca9b07b1aa4e7f4500e9f34 | 1–74 |
| Frames/PolynomialGrowth/Smoothing/SmoothMeasure.lean | 26e255b11ffc5939b7b308442daf6f70bb3ea973 | 1–44 |
| Frames/ThickPoints/Rationality/ApproximateMaximisers.lean | 7f483abe10b3d32c57da0c52d3befbf2e5db9cc2 | 1–67 |
| Frames/ThickPoints/Rotations/Nodes/AffineApproximation.lean | 97cfa97e60d341018b23a5604b32b72670b26391 | 1–42 |
| Frames/ThickPoints/Rotations/Nodes/GridInterpolation.lean | 7ea567b85eff5f67d34c209aa4ea6c767be2953b | 1–96 |
