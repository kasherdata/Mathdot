# Coherent wave joint space-time glint moments — HOLD
Existing Mathdot main ledger blob7876c5c1, FAILED_RESULTS c7d37281, centralized DOTS_LEDGER4eb97d91. Previous scalar spacetime spectral study d64d27f excluded nonlinear BRDF. The present joint slope covariance is distinct but not full Fresnel, light disk, water reflectance, SSR/IBL or native TAA. Prior ordinary harbor and glint efforts remain.
Primary sources: [Podee, Max, Iwasaki, Dobashi 2021](https://link.springer.com/content/pdf/10.1007/s41095-021-0204-1), §§3.3–3.5, Eqs4–7,17: angular/temporal water AA and per-wave anisotropic Gaussian NDF; unresolved independent-wave approximation. [Bruneton, Neyret, Holzschuch 2010](https://anato-data.inrialpes.fr/Publications/2010/BNH10/article.pdf), Eqs13,25, and [Cox & Munk measured water slopes](https://escholarship.org/uc/item/1p202179). Established roughness filtering first; actual historical renderer not replicated.

Finite space/time box moments for sum of authored traveling slopes w_i cos(θ_i). With b_i=(kx_i hx,ky_i hy,(k_i·v_cam−ω_i)dt/2), E[cos_i]=cosθ_i ∏sinc(b_i); E[cos_i cos_j]=.5(cos(θ_i−θ_j)∏sinc(b_i−b_j)+cos(θ_i+θ_j)∏sinc(b_i+b_j)). Full covariance adds coherent offdiagonal pair contributions omitted by independent waves. Approximate Gaussian expectation of exp(-||g−q||²/(2σ²)): σ²/√det(C+σ²I) exp[-.5 (q−μ)^T(C+σ²I)^−1(q−μ)]. Moments analytic for represented box but Gaussian proxy is approximation, not exact nonlinear highlight or solar disk.
27,648 calculated nonlinear slope-highlight queries, 4 wave families (coherent packet, standing, crossing, wind-six),2 camera velocities,2 footprints,2 lobe widths,18 frames,8×6 pixels. GL8³ reference, 32 independent GL12³ subset checks: reference drift maximum .0012511 narrow/.00003539 broad, mean/covariance error≤1.67e−16/1.73e−16. Run node witness.mjs. Coordinator independent replay exactly reproduced rounded stats.
| modeled method | normalized display code RMS | temporal linear residual RMS |
|--|--:|--:|
| centre |37.0616|.182416|
| generous independent wave moments |14.3716|.065785|
| joint moments |5.6342|.020967|
| ordinary 4×4×2 midpoint |3.5357|.014725|
| illustrative 16tap history (not native TAA) |24.7606|.111913|
| strong ordinary GL4×4×2 |2.9301|.010218|

Joint improves on independent all32 cases but beats ordinary Gauss just1/32. Mid-footprint broad lobe subset6912 queries: independent4.95→joint.994, midpoint1.956, Gauss.883, zero >8-code errors for joint and Gauss. Joint temporal .00578155 versus Gauss .00592544 in that subset. Wide/narrow general controls lose. No actual picture, perceptual confidence, GPU or performance test. O(N²) pairs, precompute steady-footprint sinc factors, not a demonstrated cost win. HOLD as correction only for explicitly authored sparse coherent packets if existing per-wave Gaussian filtering exists and actual game-size A/B beats ordinary filtering; no general new engine method.
