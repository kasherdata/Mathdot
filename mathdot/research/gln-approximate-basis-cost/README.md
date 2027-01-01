# GLn shared approximate basis costs (round 24)
12 distinct modules, 989 returned selected lines, absent verified canonical4252 and explicit prior screens through round23; no increase to canonical total. Pin 9924a353b78b2920c20fdf585ae0e302d6206451. Exact submodular cost requires exact theory assumptions and does not generically transfer to max-error basis budgets.

Counterexample calculated: unit directional response vectors at −20°,0,+20°. Cost(S) = smallest rank approximating each vector within residual .2. A={−20°,0}, B={0,+20°}: rank1 via ±10° axes, residual sin10°=.173648. Intersection rank1. Union rank≥2 because best common line for extremes has sin20°=.342020. Thus cost(A∪B)+cost(A∩B)=3>2=cost(A)+cost(B). No submodular greedy guarantee for angular material/lighting shared packing. Ordinary SVD/QR and explicit per-view maximum residual, adaptive splits and fallback preferable. HOLD as QA note. Calculated only, no engine/native/visual claim.

Prefix GaussianModel/RankTwo/HybridCorrelationCriterion/Degenerations/HardSubspaceWidth/:
```
CostFunction.lean 68d07769a47516f7a59418d3e4e4e6ce3112a435 L1–100
CostLimit.lean efd81957d3116e778b828e39e4799651f5a41a7e L1–96
CostMonotonicity.lean 10163bdc38b8529ee4a8f678e013e2f06a6ceec6 L1–100
Main.lean 92266a2ee78d385dc10ac015fe79b845fe52266f L1–27
PairedSystem.lean f902a03060fb09304ce96120c895e91a22c5b63f L1–90
SectionRatio.lean 880c96531f711866730b579893ffaf1b972993ea L1–71
SiteChoice.lean 1f3fb34d1a564d786205487e31f517751d41916f L1–69
TwistedCost.lean df56494faa5e7f25b5208dd6231bf4a05a09db1d L1–100
UniformTerm.lean 483d7ef1d0893183aaa4764d3cc26b0215fb347e L1–89
WidthOnVariety.lean 0cd60b850d7c91c597ca5d4e48e8c3124d7452ef L1–100
```
Prefix GaussianModel/Foundations/CostComplexityMeasures/ApproximateSpans/:
```
BohrTransference.lean eb23fc79a95bada5ef48a95b7042aadb3e2a243b L1–100
TensorProduct.lean a5a0133182d0f2ad4e0262b861955d1fa0110ac0 L1–47
```
