# Google P2 reconciliation and eight selected source techniques — HOLD
## Corpus reconciliation
Worker read the exact 95 previous source-screen TSVs at Mathdot pin f3ba433bcda8a235a1733b399a508ded8e33adda under `mathdot/research/google-math-corpus-inventory/p2-source-statements-{01..95}.tsv`. First tab field matching /^\d{4}\.\d{4,5}$/ yields 3,115 unique IDs. Previously missing batch38 blob 47cf14db796e228f53da483daf5c3a0306be08d2 yields 2109.02494,2105.05446,2101.08600,2104.14068,2106.04682,2109.06765 (coordinator re-fetched that exact file and checked all six).
- Add 17 separate IDs from first standalone ID list in the pinned P2-STATUS.md: 3,132.
- Add TSV96 from review/grumbus-google-p2-intake-3155-rrr-blocks at mathdot/research/public-proof-intake-grumbus-3155-rrr-blocks/p2-source-statements-96.tsv, blob 3e098f3aadf611450dca1933efa6e3f45db53759: 23 distinct, total 3,155.
- From central pin a734f82d41a3205a04fd99fbc893b61f5f45d1e5, fetch four README folders google-p2-six-more-sources, google-p2-eight-more-sources, google-p2-eight-more-temporal, google-p2-eight-more-convergence under mathdot/research. Extract /^- (\d{4}\.\d{5})/m across all lines: 6+8+8+8 distinct, total3,185. Sorted IDs + final LF UTF16-codeunit FNV1a64 c9c26da4775a94bf.
- Independently read all 25 distinct metadata_blob references in TSV39–95, exact metadata bodies, filter priority P2, union11,003 unique. Every prior3155 plus all30 central and eight new IDs present; no P1 overlap check.
- New eight below are disjoint: **3,193/11,003 selected-source identities, pending canonical adoption**, sorted ID fingerprint d39fcb395b8a2116. Coverage means selected source bodies/passages were screened for transferable methods, not all proof lines or independent Lean verification.

## Eight new actual source bodies
8,724 total module lines retrieved, selected statement/body passages actually examined. Repository `google-deepmind/formal-papers-YYYY`. Module paths `arxiv/{ID}/Papers/arxiv_{ID with underscore}/{module}`. Pins by year: 2026 f9d1bd914e884d4f49573abc7aa3f2ba82fec413; 2025 2b76adaaed316373e74e4d8467083fc1f8d8b6c7; 2024 386f845dce130a8604f86e8df99303918c544a9f; 2023 b88130070ffb844bc77a5c0ce553e87c8954dea7; 2022 3945eb921d3385b07ded8c4eca6bd2645f624f10; 2021 44d59df0aa601f2129f6a1eab8d44caedfddbccc.
- 2605.11641 MaximalEnclosures.lean blob 4d4f84e3dca7f6656cc7e55e0b66f1c2afd48361 L727–752,863–896. Certified polynomial sub/supersolutions bound a specific radial ODE radius/terminal height. Conventional interval/Bernstein offline certification, not arbitrary fluids.
- 2603.20641 DelayRepresentation.lean blob 9f1250339732c5c0cbe10ef0c96f034f5d77569d L749–821,838–874. Exact derivative from known linear observable closure and nonsingular delay-evaluation matrix. Rank restriction. See modeled experiment.
- 2510.05707 EquilibriumAnalysis.lean blob 6507812470ff54a2385dcc57688e8ea4579be492 L535–578,594–680. Euler overshoot/chatter counterexample; continuity restored with base field zero at equilibrium, bounded Lyapunov function and gradient lower bound. Ordinary spring/damper and discrete stability checks still required.
- 2409.09810 GridLocality.lean blob 4f234eca5960d313de36ee528c71ae8a009e6265 L590–610,655–677,738–762. Local TV block overlap ≤8m, active region ≤(m+2)², PSF radius ≤m implies neighboring-block sparsity. Ordinary exact stencil halos suffice; nonlocal kernels and global convergence not implied.
- 2301.00701 ProximalAdaptive.lean blob b1123654f99d1652155cebbfa3ccc7f0a2f9cb52 L526–584. Adaptive proximal λ=‖∇f‖^−((p−1)/p), valid convex objective/nonzero gradient. Exact proximal subproblem may be expensive; no FPS claim.
- 2210.09125 EnergySchur.lean blob 2ad08070d92f1495153fa9f34a7e2611c18fe063 L364–436,563–594. UV disk conformal energy area penalty and collapsed-map counterexample; harmonic extension −Lii⁻¹ Lib Fb assuming invertibility. Ordinary sparse harmonic/LSCM first; total signed area insufficient to certify nonfolding.
- 2209.02853 ImplementationCN.lean blob 891f7b3828bb49aaf635808aaf36398550683afd L60–112,194–241. Two shared-operator Crank–Nicolson linear subproblems plus scalar superposition. Reused factorization/multi-RHS conventional, only same operator; no unrestricted fluids/collisions.
- 2111.00409 QuadraticProgram.lean blob 937631d2ead42f18ba3da76b33c80f8589f1cf4e L254–267,395–406,469–499. Constrained impulse-response fit with steady-state gain and quadratic KKT residual. Ordinary equality-constrained ridge; authoring sanity check.

## Modeled two-mode decay estimator
For y(t)=a exp(−pt)+b exp(−qt) uninterrupted and known modes, dy/dt=w0 y(t)+w1 y(t−h), w1=−(q−p)/(exp(qh)−exp(ph)), w0=−p−w1 exp(ph). Existing delay identity, not new algorithm. Strong state-aware exact propagation wins if available; only consider if explicit state unavailable. Three-sample minimum-noise mode-exact estimator projects [w0,w1,0] onto v⊥, v=(exp((p+q)h),−(exp(ph)+exp(qh)),1).

Original calculated 14,400 cases: 4 conditions ×30/60/120Hz ×1200, LCG seed89231, multiplier1664525, increment1013904223; amplitudes .1–1, rates .5–2.5 and4–16, sample t .1–.8 sec, independent uniform ±.001 sample noise, hidden third amplitude .02–.20, rate20–45, wrong known rates +10%/−10%. RMS at 60Hz:
| condition | backward | BDF2 | two-mode | three-sample |
|---|---:|---:|---:|---:|
| matched noiseless | .05419 | .006963 | 3.37e−15 | 2.87e−15 |
| matched noisy | .07541 | .08895 | .04477 | .02036 |
| hidden fast mode | .06498 | .01075 | .004455 | .01057 |
| incorrect rates | .05481 | .007592 | .006461 | .01322 |

At120Hz incorrect rates, ordinary BDF2 RMS .001667 vs two-mode .003197 and three-sample .006462, two-mode wins0/1200; exact state solver is exact for this analytic proxy. HOLD specialist offline motion analysis only, reject unknown or changing modes, forced motion, target switches, collision, poorly conditioned rates, nonlinear pose space. No native/GPU/timing or visual claim; no theorem verified.

Coordinator independently reran the exact submitted JS; results match the reported rounded RMS and win counts. See study.mjs and results.json.
