# GLn: weak-coupling banded solve (round37)
constantterm/gln@9924a353b78b2920c20fdf585ae0e302d6206451, GaussianModel/TensorProducts/, 12 distinct1428 returned lines, canonical4252 unchanged, source-only.
- Cycles/Cells.lean 7d6a0f42d3463165b53f23d1fe7f2f4eb72246da L1–120
- Cycles/Frame.lean dc7ecbf806c84e1a6fa2e2f02115affc1c6f001c L1–120
- Cycles/Tube/Matrices.lean 6de8ae006584af896b55a8aa8f2526668d6e58aa L1–120
- Cycles/Tube/StandardLatticeCoordinates.lean a417ba1e7eabd499e62650bfcd96bf8cc846f4e6 L1–120
- Cycles/Wall/Basis.lean 03ee2c292dd9ddddfdb9bf0f381cb9cd2e55b35b L1–120
- Cycles/Wall/Patch.lean 42bb1d15332e889509af477aee2e6eb014ba9da3 L1–120
- Windows/Covectors.lean d941ab7447e70ed84005d475bcd94238da6c45c4 L1–120
- Windows/Dual.lean 17486fc8cd01274332c3b722343c70e0958555bb L1–108
- Windows/Frame.lean 9152f3580e3d6f8763f7a0c8358f001404e14566 L1–120
- Windows/Period/ShortestPeriod.lean 9df63cd1f098d963afca8f35fa5c79b72b1df78c L1–120
- Windows/Period/StandardFlag.lean 50a9ea56d5a3749e32f942cd8a035188de973163 L1–120
- Windows/TriangularMatrices.lean da29f282c738910c943aa30106b2464bb21dda8f L1–120

Windows/TriangularMatrices L25–55: A=L+E, x0=L^-1b, xj+1=x0−L^-1Exj. q≥||L^-1E||∞ via triangular recursive absolute row bound; error≤q^(j+1)/(1−q)||x0||∞. 1792 calculated diagonally dominant16×16 pentadiagonal (seven eps .001,.005,.01,.025,.05,.1,.2,256 each, diag .9–1.1, lower±.35/.15, two upper±eps). eps .01 RMS infinity x0 .010445,x1 .00009084,x2 .000000810; eps.05 x1 .002358,x2 .00009927. .001 tolerance one-step767/1792, two1109/1792, zero observed bound violations. Ordinary prefactored pentadiagonal solve58 dot terms/16 reciprocals, correction87/32 plus guard. HOLD practical, ordinary exact stronger; no proof/rig/physics GPU timing.
