# GRH Lib: Bézier grid reuse (round39)
lsernau/grh-lean@72fead102f663d5c7a407964a13dc0cf9d977207 prefix grh/src/Lib/. 8 distinct L1–250,2000 lines, cumulative326/495.
- General/Groups/BesselGroups.lean 74f8b359e84611a41fdd5902506e22ef843fe344 L61–82,205–243
- General/NumberTheory/FrobeniusOrbits.lean 9d90fe5657aa59b07ae9632911d69f5a7d6fc423 L193–239
- CM/FormalGroup/IntegralParameter.lean cfdbb9d50524fbe6eb8f9681f93fa472b1883a69 L84–125,146–184
- ClassField/LocalDuality/DualityInequality.lean 45ca4315c297c967efba8473980d634e64c135b8 L65–144,183–219
- Weil/DualPair/WeilAction.lean e23b7e7e9f20d66f871193037d31f0c1a255c0e1 L84–140,182–189
- SiegelWeil/RallisInner/Doubling.lean f65aa29a0fc0dbc2213bc4963ca629403b0a6f62 L61–84,157–188
- Shimura/ThetaModuli/ThetaFamilyRigidity.lean 3f12c6abec2b1981ba32a353fdc27a4a2314a5c0 L122–173,233–241
- PadicHodge/Kisin/Modules.lean f59793395f0f8f2f2bcaf222aaeb434745703f4c L92–112,142–147,210–237

Standard separable bicubic Bézier positions and derivatives. 64 seeded4×4 perturbed nets,16×16 samples,147456 scalar position/derivative comparisons f32 separate rounds vs f64. Direct16-weight RMS5.4704e−8 max6.3204e−7; two-pass shared rows RMS5.1751e−8 max6.6183e−7; direct vs sep max5.9605e−7. Products per component entire grid direct 3×256×16=12288 vs 2×16×4×4+3×256×4=3584 (70.8% reduction calculated only, excludes weights/storage/normalization/sync/tessellation), separate point44 vs48. HOLD authored parametric reuse only, standard separability, ordinary mesh/normal map/hardware may win; no proof/GPU/visual claim.
