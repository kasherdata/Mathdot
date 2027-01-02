# Anthropic formal-math r11 — exact shutter Gaussian splat (HOLD)
Pin anthropics/formal-math6bb031d7ecd6f25331359cd20e5d4333f389da9b.12 new selected files947 lines total128/6480. RankOne and r9 completing square: ordinary rank-one moment-matched covariance Σ+vvᵀ/12+I/12 (amplitude amp√(detΣ/det(sum))) vs exact constant-velocity time integration. 2048 footprints4 groups broad short/long thin long/subpixel short, reference exact time64² spatial Gauss, 32vs64 max alpha2.733e−8 CDF shared. Display RMS codes static EWA .823/24.381/10.013/6.936; rank-one .443/4.922/1.910/4.285; exact time center6.227/2.494/6.857/33.339; ordinary4²×16 .315/.153/.790/.932;8²×8 .0831/.2062/.3898/.1328. Exact time spatial Gauss4² .000834/.000645/.756/2.121;8² .00000137/.000000042/.251/.299;16² .000000145/.000000007/.006127/.008675. Empirical minor std≥.25 4²,≥.12 8² else16² RMS .000834/.000639/.006128/.009052,max .00595/.00494/.10402/.18338, zero >1; mean CDF pairs16/16.19/233.13/182.31 versus512 regular evaluations; each exp+2erf, cost unmeasured. LCG0x316bbf19; log ranges major,ratio,|v| [.45,1.8,.7,1,.1,.7],[.45,1.8,.5,1,3,9],[.12,.65,.08,.4,2,9],[.06,.3,.5,1,.2,2]; minor floor.04. θπu,v angle2πu,amp .4+.5u,t0=u−.5,off=(u−.5)*2.2min(major,1.2), center=v*t0+perp off. Q=Σ^-1,k=vᵀQv, μ=vᵀQr/k; exactTime=amp exp(−.5(r−μv)ᵀQ(r−μv))*√(2π/k)*(Φ[(.5−μ)√k]−Φ[(−.5−μ)√k]). Display same as r9. Conditional simple constant-velocity Gaussian only no occlusion/overlap/changing depth; ordinary controls, no actual native/GPU/proof claim.
Paths lattices/proof/QL/LinAlg:
Gram/Block.lean 2cf5cbf6aee622d94d4699bed3d52b14ccb16c50 L27–59
Gram/Pivoted.lean 06133abdf6f6b3aba5eaab00ee188f0acd86e900 L21–55,70–92
Gram/Schur.lean c7c4dc5c1f146450ef194b40a0f6c72bde43a14b L57–100
Gram/Root.lean 08f0e440e288e641d743c74dc55f547c3c543717 L20–34
Gram/Hadamard.lean dee67e4489dbf6818caf371000e31fdde1a6c570 L23–39
Matrix/Gershgorin.lean 66bd5076af9d094cc5187406bfd29f40b8556a08 L16–19
Matrix/Inverse.lean dc66d72492f38a9aa055719e64585674cc608832 L20–34,45–52
Positive/RankOne.lean c8244a9f6d7a32b4ec00a3f72a50c48858938baa L23–30,51–75
Positive/Factor.lean 7d1c50fb2c401d39e9986947a0555f25818a4f72 L21–26,50–64
Positive/Frame.lean 9f2ddcd3808c633b02aebb10f29ec0b97f4c1b2a L29–53
Positive/Interlacing.lean 2fdf1f226dceabf7fe42232af0e64350babbeac6 L68–94
Form/Residual.lean c87f8ec1e2d1973c3a351aaa4c26501319e4e772 L33–50
