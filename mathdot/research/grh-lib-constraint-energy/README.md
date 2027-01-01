# Constraint projection energy guard — GRH source screen, round 27

**Disposition: HOLD, existing numerical QA.** 8 distinct source modules, 2,000 selected lines; proposed dedicated intake 230/495. No theorem or proof verification. No engine or hardware test.

## Transfer and ordinary baseline

The source in CoprimeFactors (146–168, 192–196) treats same-image idempotents and exact shear conjugacy. This suggests a useful caution for constraint projection: a correct output subspace and idempotence do not imply energy dissipation. For a homogeneous fixed velocity constraint y=0, take \(E=\begin{pmatrix}1&10\\0&0\end{pmatrix}\) and \(Q=\operatorname{diag}(1,0)\). They are idempotent, have the same range, and Q E=E, E Q=Q. For unit mass and v=(0,1), E v=(10,0), therefore energy ratio 100; Q v=0. These are calculated examples, not observed engine failures.

Ordinary mass-metric projection \(P=I-M^{-1}J^T(JM^{-1}J^T)^{-1}J\) with SPD M and independent rows of homogeneous J is M-norm nonexpansive. For moving contacts and restitution, energy may be transferred legitimately; apply the guard only to the frozen homogeneous problem. LevelCut illustrates actual commuting factor actions, not arbitrary constraint projections. Existing ordinary active-set/weighted Schur solves remain preferable. No new algorithm proposed.

## Source receipts

Pin \(72fead102f663d5c7a407964a13dc0cf9d977207\) in lsernau/grh-lean; each returned L1–250. Exact paths and selected arguments:

| Source | Git blob | Relevant lines |
|---|---|---|
| [Adelic/QuotientMeasure/UnfoldingInStages.lean](https://github.com/lsernau/grh-lean/blob/72fead102f663d5c7a407964a13dc0cf9d977207/grh/src/Lib/Adelic/QuotientMeasure/UnfoldingInStages.lean) | `dfa436edab6caccdb3996f9db96059078b8a3aa8` | 84–141,182–244 |
| [Adelic/Reduction/DefiniteClassSums.lean](https://github.com/lsernau/grh-lean/blob/72fead102f663d5c7a407964a13dc0cf9d977207/grh/src/Lib/Adelic/Reduction/DefiniteClassSums.lean) | `39867f77e7c5c807180a74a811a1641bff823b70` | 63–142,144–171,221–228 |
| [Adelic/TraceFormula/CoprimeFactors.lean](https://github.com/lsernau/grh-lean/blob/72fead102f663d5c7a407964a13dc0cf9d977207/grh/src/Lib/Adelic/TraceFormula/CoprimeFactors.lean) | `baa27caa56253b65b27eee7d6a3127694dff37a1` | 57–95,146–168,192–196 |
| [Adelic/TraceFormula/LevelCut.lean](https://github.com/lsernau/grh-lean/blob/72fead102f663d5c7a407964a13dc0cf9d977207/grh/src/Lib/Adelic/TraceFormula/LevelCut.lean) | `7e6a7937df358626f20cd0453086646c6a177219` | 54–92,118–143 |
| [Cohomology/Hodge/Kunneth.lean](https://github.com/lsernau/grh-lean/blob/72fead102f663d5c7a407964a13dc0cf9d977207/grh/src/Lib/Cohomology/Hodge/Kunneth.lean) | `bd664997dfe0d75f87b744afe7b6415ed50be672` | 45–93,193–224 |
| [General/Geometry/DenseComplexPoints.lean](https://github.com/lsernau/grh-lean/blob/72fead102f663d5c7a407964a13dc0cf9d977207/grh/src/Lib/General/Geometry/DenseComplexPoints.lean) | `d05d6f2ae1b68d28808866fffee87d9b93d98386` | 42–67,99–150 |
| [Weil/Periods/Unfolding.lean](https://github.com/lsernau/grh-lean/blob/72fead102f663d5c7a407964a13dc0cf9d977207/grh/src/Lib/Weil/Periods/Unfolding.lean) | `0d97c14cd78f81c226c3ba2aee539d76616781bc` | 52–85,151–222 |
| [Weil/DualPair/FiniteAction.lean](https://github.com/lsernau/grh-lean/blob/72fead102f663d5c7a407964a13dc0cf9d977207/grh/src/Lib/Weil/DualPair/FiniteAction.lean) | `f85b70dace5a6bb2a5123aed4acfe92f16bc98c1` | 65–99,100–141,173–229 |

Other transferred observations: integration in stages assumes appropriate measures/absolute integrability; exact factorization of tensor products does not imply arbitrary projected factors commute; density arguments require their mathematical hypotheses and do not certify identity from finite samples. Ordinary methods win.
