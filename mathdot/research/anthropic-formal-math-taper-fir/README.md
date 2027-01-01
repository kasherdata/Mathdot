# Anthropic formal-math round 4 — finite sampled taper comparison (REJECT)

Pinned anthropics/formal-math@6bb031d7ecd6f25331359cd20e5d4333f389da9b, 12 distinct zeta23 source bodies, 1119 selected lines; combined44/6480. No proof verification or complete read. C³ polynomial x⁴(35−84x+70x²−20x³) and Gevrey-2 integral of exp(−1/x−1/(1−x)) normalized trapezoid65536, linear interpolation, norm .007029858406609561, both clipped outside[0,1]. Plateau window rho((R−|n|)/w), R=8/16, w=R/4, times .25 sinc(.25 n) and DC normalization, 17/33 taps. Ordinary cosine, box, Lanczos, Kaiser, standard symmetric DC-constrained LS. 8193-bin frequency grid f=.5i/8192; pass<=.1, stop>=.15, skip transition. 17 taps source and cosine identical pass/stop RMS .0989014/.0412075, peak stop .166788, overshoot .1214. 33 taps: cosine .0340066/.0234620 peak .0895415 over .0807799; C³ .0327951/.0254570 peak .0937030 over .0809823; Gevrey .0321767/.0265277 peak .0958317 over .0810858; ordinary Lanczos .0214288/.0112732 peak .103281 over .0737741; DC-constrained LS 4097 train bins, equal band average weights, H=1+2sum_j h_j(cos(2πfj)−1), .00812926/.00959773 max pass .0386772 max stop .0753482 over .0805370. 17-tap LS tradeoff .0366892/.0487029. Ordinary wins 33-tap general comparison; no GPU, texture visual or actual native claim.

Paths relative zeta23/Zeta23/:
- Taper/Basic.lean 46c2dd65ed6917a6d31195e4e2c4c3edd7a1e208 L48–78,80–100
- Taper/Decay.lean 67c96e7c3575ca2a9acaf1f66e4172a190ed7a42 L25–45,58–100
- Taper/Fourier.lean 41ef273659adeaf754c97c5613253e7bfe5be01f L7–25,55–94
- Taper/GevreyPhi.lean a684395a18eab9a81fea0f66170b2ccae941ac7b L17–25
- Taper/GevreyRamps.lean 7b826885dbe6402f5cf219920a1667afaffb4f06 L7–14,29–64,78–100
- Taper/Norms.lean bacc3dc794637292679c0c4fe4e9f2ed74c05b70 L16–20,46–69
- Taper/Gevrey.lean df944f8bb21f78243c91cc7bbfdd5d03ccac1987 L9–27,50–67
- Taper/Params.lean bec20859e5d0cc8da838a0deb71b503e3502857a L50–96
- Taper/Strip.lean c9f0745b73ec50906dafebaea1a31c78b55b8066 L54–94
- FromPNTPlus/Sobolev.lean 4cc5a5a46d98f4b603b44282490fa1d35ff2de56 L22–40,81–99
- FromPNTPlus/EulerMaclaurin.lean f3ca3c690fab42b9c3dacef30669f66259bf826f L27–39,80–92
- FromPNTPlus/SmoothExistence.lean 571ddc94784d8e3249130f32c246c69ba13d1c8c L22–25,57–69
The FromPNTPlus sources credit upstream AlexKontorovich/PrimeNumberTheoremAnd revisions 6a380f0c4658c04a420a9eb00b1ed62a1e3fde01 or 10e1218932db7e2432aa5881d750acb819e91f19, not novel Anthropic-generated math.
