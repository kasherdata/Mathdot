# GLn source intake: reciprocal approximation residuals

Source-only receipt, public constantterm/gln commit `9924a353b78b2920c20fdf585ae0e302d6206451`, recursive tree `67b01c7c25b2ab0d38bded4db7c131a31dd541ce`. Canonical prior 1452 at `544555fed5fc5f1f57f8977b1f068c137db1d149`. Read 74 complete source files; retained 50 pure mathematical modules, 99 actual selected proof/term body anchors, 7062 LF-split lines, all exact tree/content blob matches. Zero overlap against conservative prior source set (canonical and additional tracked paths). Proposed 1502 after adoption, not a completion denominator. Excluded modules not counted. TSV fingerprints FNV1a64 over UTF-16 code units of body excerpts joined by LF; exact source blob SHA authoritative. Source screening only, no Lean execution or proof verification.

## Actual source technique

- [PolynomialInequalities.lean](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/SteinbergForms/FilledFibre/Cells/Mass/PolynomialInequalities.lean), blob `63c951c59de795f7d9a5526d3f29284a29fda6cb`: L45–60 constructs approximate inverse from nonzero magnitude lower bound and polynomial subalgebra; L62–77 bounds inverse differences using denominator lower bounds and product residuals. This is in nonarchimedean context, so do not directly transplant valuation norm simplifications into ordinary floating point.
- [NewtonBasis.lean](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/SteinbergForms/Sheets/Lines/NewtonBasis.lean), blob `71cca62a224b00b4eabda58bb4c0d50fbeea8e5a`: L19–22 factors periodic-node Newton basis; L38–42 establishes exact coefficient extraction by evaluation of monic quotient. This is ordinary algebraic structure, not a claim of novel interpolation.
- CompanionMatrix.lean L41–54 uses divisibility by a power of a node factor to preserve Taylor coefficients under polynomial remainder; real Euclidean numerical conditioning remains separate.

## Independent finite rendering analogue (no implementation)

For a known positive real denominator x in [m,M], 0<m<M, a polynomial reciprocal approximation p of degree at most n-1 can be designed around its *relative* rational residual r(x)=1-x p(x). For any nonzero interpolation nodes a_1,...,a_n, p defined by the exact polynomial quotient
```
p(x) = (1 - product_j(1 - x/a_j)) / x
```
is indeed a polynomial since numerator vanishes at 0. It interpolates 1/x at all nodes, repeated nodes preserving derivatives to their multiplicity. The exact relative error is product_j(1-x/a_j), and absolute reciprocal error <= max |r|/m. Never evaluate the expression by performing a divide and then claim a reciprocal saved; use offline coefficient construction and guarded polynomial evaluation.

A stronger standard control is Chebyshev residual on interval [m,M]. Define z(x)=(2x-M-m)/(M-m); z0=-(M+m)/(M-m)<-1. Let r(x)=T_n(z(x))/T_n(z0) for Chebyshev polynomial T_n. Then 1-r(x) is divisible by x, with exact maximum relative residual 1/|T_n(z0)| < 1 for n>=1. This gives a positive reciprocal approximation throughout the certified interval. Stronger still in practice: ordinary hardware reciprocal + optional Newton refinement, division, correctly rounded lookup/interpolation and tuned minimax coefficients, not a naive series. A polynomial approximation may well be slower.

For an authored rational function N/D with denominator D>=m, approximations Ntilde, Dtilde satisfying |N-Ntilde|<=deltaN, |D-Dtilde|<=deltaD<m, |Ntilde|<=A, and reciprocal candidate p on actual [m-deltaD,M+deltaD], bounded |1-Dtilde*p(Dtilde)|<=e, one explicit absolute error certificate is
```
|N/D - Ntilde*p(Dtilde)|
 <= deltaN/m + A*deltaD/(m*(m-deltaD)) + A*e/(m-deltaD).
```
This is just the triangle inequality and difference-of-reciprocals identity; include independently verified coefficient quantization, interpolation, rounded operation, and input domain bounds. No guarantee of positive N, monotonicity, conservation, or cross-channel behavior unless separately established. If x approaches zero or sign/denominator domain differs, reject. Known reciprocal/ratio evaluations only, no inferred optical transport, no arbitrary radiance reconstruction.

Potential narrow use is an offline compact rational material-response table on a known bounded parameter cell (e.g. an authored angular fit where denominator itself is approximated), carrying explicit decoded denominator and residual certificates, rather than replacing frame-wide division. Compare full native LUT, ordinary interpolation, direct fitted polynomial/rational evaluation, hardware RCP, standard minimax and same byte/read budget. Evaluate actual unzoomed gameplay and closeups with motion/material extremes, ensure physically relevant branch/floors are preserved. No source evidence establishes faster or prettier GPU rendering. HOLD candidate until ordinary-first visual/memory benefit; no new shader.

## Coordination

Fresh Mathdot main `bf6c9467a24c384a09d6a12cf8eea650d17ce5eb`, ledger `184867dbd58008d5f5c85144749bffd0cbe3bf1d`, failed results `c7d37281d2a4489cb4f1eae6caff17fdd07e90d5`, SWARM `166528b06d233a172ccf77c65566c048a87c9843`, Cloud board `2d14e92e0778077b47344d749868113749e1262f`, unchanged before archive. Source-only isolated review, no PC, engine, main or shared file changes. No prototype, proof verification, visual or GPU measurement.
