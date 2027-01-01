# Deeper Dec31 source review: Gaussian quadratic phase and slope moments (HOLD)

Pinned OpenAI release [a2bbc6fd79ca59f967fa6599169d1e688ca75185](https://github.com/openai/math/commit/a2bbc6fd79ca59f967fa6599169d1e688ca75185). Additional selected equation and argument sections from all 55 Dec31 history-listed manuscripts are indexed in deep-source-anchors.tsv; every path and blob joins the earlier exact source manifest. These are targeted formula/argument reads, not complete proofs or dependency verification. Current Mathdot ledger, failure register, swarm and cloud boards were checked. Prior rejected solenoidal tree and circle guard not repeated. Other source techniques (finite group quadrature, harmonic expansions, interval conditioning, symplectic radial homotopy, wave packet transport, finite rank certificates) retained with limits in manifest; no runtime claim.

## Independent formula

Navier–Stokes III [L6264–6347](https://github.com/openai/math/blob/a2bbc6fd79ca59f967fa6599169d1e688ca75185/preprints/Robust-blowup-in-unforced-3D-Navier-Stokes-III-Pressure-feedback-in-a-viscous-shear-flow-December-28-2026/build/main.tex#L6264-L6347) expands a Fourier multiplier about local carrier frequency by dechirping its phase and applying symbol derivatives to envelope derivatives. Newtonian semiclassical paper V [L2982–3030](https://github.com/openai/math/blob/a2bbc6fd79ca59f967fa6599169d1e688ca75185/preprints/Newtonian-explosions-and-superlinear-escape-in-the-semiclassical-limit-December-29-2026/build/main.tex#L2982-L3030) explicitly uses Gaussian smoothing. Combining these ideas suggests an independent, classical complex-Gaussian calculation for procedural curved grain/height detail, not a theorem the authors claim for graphics. This is distinct from previous Mathdot quadratic box-footprint sinc or harmonic Gaussian stamp methods because it retains the full quadratic phase under a Gaussian footprint and produces mean and second slope moments.

Let z~N(0,I), phase φ=t+p·z+½Σk_j z_j² in whitened principal axes, scalar height h=A cos φ, real world gradient of phase g+Bz, slope s=-A sinφ(g+Bz). With q_j(n)=1-i n k_j, v_j=1/q_j, μ_j=i n p_j/q_j, F_n=exp(i n t) Π_j q_j^-1/2 exp(-(n p_j)^2/(2 q_j)) (principal square roots; positive real part of q), E[e^(inφ)]=F_n. Then E[s]=-A Im[F_1(g+Bμ_1)] and E[ssᵀ]=(A²/2)[ggᵀ+BBᵀ-Re(F_2((g+Bμ_2)(g+Bμ_2)ᵀ+B diag(v_2) Bᵀ))]. The covariance additionally subtracts the outer product of the mean. No angular or pixel supersampling is needed in ideal arithmetic for exactly quadratic phase under this Gaussian; this is not a finite box/mip/sample guarantee. For explicit added phase c z_1³, complex first-moment error is bounded by min(2, |c| E|Z|³)=min(2,2√(2/π)|c|) via |e^(ia)-e^(ib)|≤|a-b|. This does not bound slope moments for cubic, nor infer a global derivative certificate from local gradients.

## Quantitative original CPU arithmetic

Run `node gaussian-phase-gate.mjs`. Original hosted JS fixture independently rerun by coordinator; numeric results in results.json. 60 independent seeded cases (12 each curvature cap 0,.3,1,3,6); randomly rotated anisotropic Gaussian footprints and phase gradients in [-7,7], amplitude scaled for bounded slope. Compared ordinary affine analytic phase, 8²/16²/32² Gaussian-Hermite and independently refined midpoint192² reference on [-8,8]². Midpoint128² cross-check worst 4.034e−6 in strong-curvature second slope moment; Hermite mass/variance/fourth moment cross-check near 1,1,3.

Overall RMS complex color components, mean slope components, second slope components:

| Method | Color | Mean slope | Second slope |
|---|---:|---:|---:|
| Exact | 7.590e−16 | 1.744e−16 | 2.837e−13 |
| Affine | .038589 | .013946 | .011415 |
| GH8² | .208517 | .061153 | .006612 |
| GH16² | .065291 | .017252 | .010498 |
| GH32² | .021394 | .012077 | .005343 |

Exact maximum absolute discrepancy across any component: 3.447e−12. GH32 underresolved the nonlinear phases and second harmonic, so midpoint refinement is the reference. All zero-curvature affine controls matched exact. For explicit cubic coefficient sampled independently, 35/60 satisfy .025 complex-error bound, zero observed violations, max admitted actual .003917, overall worst .070099. These are numerical checks of original formula, not renderer speed or theorem proof validation.

## Applicability and disposition

Explicit procedural material exposing quadratic phase and gradient/Hessian with Gaussian footprint (or independently certified small remainder for first moment). Can avoid art texture sampling for such a specialist and generate subpixel slope statistics for later validated roughness closure. Do not apply to arbitrary normal textures, box/hardware filters, phase discontinuities, unknown cubic residual, or claim direct BRDF accuracy from slope moments. True baked texture mip/anisotropic sampling remains the strong ordinary comparator for visible art. A 128px synthetic displayed normal/grain swatch comparison against mip/anisotropic EWA was prepared but cloud transport reset before results could be verified; unrun/unconfirmed, no image or visibility claim. No GPU timing, no engine changes. HOLD native/game viability pending an actual visual and full-cost GPU comparison; retained as analytically exact specialist candidate, not a blanket graphics gain.
