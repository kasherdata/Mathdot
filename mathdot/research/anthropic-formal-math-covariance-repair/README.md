# Anthropic formal-math round3: covariance repair versus precision
Same primary official anthropics/formal-math pin6bb031d7ecd6f25331359cd20e5d4333f389da9b. 12 distinct new files,866 selected lines, cumulative32/6480 across these three screens; no claim whole proof verified. Prefix lattices/proof/QL/:
- Analysis/Distort/Map.lean b0e9d338b314aae0f5bb1d88c27d09065be3aad2 L28–50,87–105
- Analysis/Distort/Family.lean 0d79ee97bfb51002a70c00c1bfc28121b27ae506 L27–60,69–87
- Analysis/Operator/Sqrt.lean ff625cb143c6840fb8190cac3187e774dc6fdab3 L21–52
- Analysis/Matrix/Functions.lean f44babf18fd98ab6bf1603fc1090ffdd45ca4d89 L34–48,54–81
- LinAlg/Euclid/ProjAlong.lean 4bf22ab11ed236bb9815df4aaf3bdcbe82f2ba45 L24–60,65–82
- LinAlg/Euclid/DualFamily.lean 84db7aa998d4edd68ea8716556e873268b73d7c9 L28–56
- LinAlg/Euclid/Gram.lean 3976120c09a1a0afcd2429b95ad37640afb639de L36–54
- LinAlg/Euclid/GramSchmidtNorm.lean 7ca8580035ae28dbe7561d964b1285ff6aff519c L20–54
- Analysis/Metric/Net.lean 17111b5031794313b182b9eb79b55a62f82a264a L20–38
- Analysis/Measure/BallVolume.lean 9f1028ccce503c62ef2656078577c3d797669567 L27–62,66–69
- Analysis/Calculus/SecondDerivative.lean 75c438a77537f6c1c7feb899e592f140fda7b326 L21–40
- Analysis/Operator/Order.lean 2d760577f4fd0f12f7f64ab57948201806d94a45 L21–49,59–80

Positive-part nonexpansive PSD (Functions L66–81), normal slope moments ordinary LEAN https://userpages.cs.umbc.edu/olano/papers/lean/ and ordinary nearest PSD Higham 1988 DOI10.1016/0024-3795(88)90223-6. 8192 computed 2×2 Gaussian covariances means, signed/Bx,By,Mxy 8/16 quantized127/32767, unsigned Mxx,Myy255/65535; reconstruct M−BBᵀ. Raw8 indefinite3821/8192, raw16 637 (narrow). Ordinary diag clamp and b±√ad vs PSD eigen clip,16bit PSD; base variance .0025 each axis. 13 slope points true mean and covariance ellipse radii0,1,2 six angles nonzero (106496), normalized Gaussian relative true peak, mean unquantized isolate covariance. Frobenius RMS raw8 .00457078, corr .00359576,PSD8 .00390707,PSD16 .0000176118. PSD improves/equal raw all8192 as expected; corr closer3046 vs PSD577 others ties. Lobe RMS corr .0900016 PSD8 .0984895 PSD16 .000733186, worst1.1793/1.05479/.008330. Narrow raw invalid1688, corr lobe .09825 vs PSD.11617; mean cancellation1639 invalid corr .11265 vs PSD .12603. Moderate/isotropic PSD .08483/.04719 vs corr .08795/.04819. Seed0x41a93df2 xorshift32 z^=z<<13; z^=z>>>17; z^=z<<5, outputs(z>>>0)/2^32; group order narrow/moderate/isotropic/mean-cancel2048 each. Draw λ1,ratio,angle,μx,μy. Narrow λ1=10^(-4+2u),ratio10^(-4+3v),meanRadius.55; moderate10^(-2.5+1.7u),ratio.01+.29v,.55; isotropic.002+.058u,ratio.6+.4v,.55; mean-cancel10^(-4+1.7u),ratio.01+.99v,.8. λ2=λ1ratio, Rθ, θ2πu, μ=(2rand−1)radius, sample h=R diag√(λ+base) r(cosφ,sinφ). Model amplitude sqrt(detTrue/detEst)exp(−.5hᵀΣest^-1h). Source PSD minimizes change to noisy input, not error to known truth. REJECT as novel, ordinary higher-precision stronger at80 vs40 bits; HOLD known safety repair after filtering, no asset, visible/GPU or proof claims.
