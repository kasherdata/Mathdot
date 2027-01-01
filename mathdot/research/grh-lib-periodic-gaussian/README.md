# GRH Lib: certified direct/Fourier periodic Gaussian texture

+8 proposed134/495 dedicated source modules, 2,040 returned lines, pin72fead102f663d5c7a407964a13dc0cf9d977207, grh/src/Lib/ prefix; not proof verification.

|Path|blob SHA1|selected lines|
|---|---|---|
|ClassField/HeckeL/IdelicThetaSum.lean|8cdbf79144cc9ea53608376f6fddec9f398927e9|43–66,83–90,147–180,257–292,305–330|
|Weil/MixedModel/RealTheta.lean|01c2e0535722b0101f2d63b6703a4dae2bd46cd7|58–101,130–180|
|Weil/Construction/ThetaDictionary.lean|f8265fc2c06dfe2a734c5762e5c9cb0303c42fff|53–72,86–125|
|Weil/Construction/ThetaJets.lean|c7ed17aac42969997072b1b5dd121f062f991547|90–146,147–180|
|Weil/CompactLift/ThetaKernelDefs.lean|a66c061fd6f285be43ad79ddde3f5262d05c8231|44–77,99–105,133–180|
|CM/Sigma/ThetaSections.lean|b3713ad838e358d2595d745d50f4a6b943a1a72c|72–108,175–198,219–279|
|Shimura/ComplexTheta/AppellHumbertData.lean|1325f8454412763872c5b3c525c5cdc38f9dc9bc|97–119,144–179,207–245,256–280,314–326|
|Shimura/ComplexTheta/DimensionFormula.lean|94eb8e243e6adc9c676b370050358d5e051e10fd|71–149,150–205,214–250,257–327|

Ordinary real normalized periodic Gaussian Gσ(x)=Σ_n exp(-(x-n)^2/(2σ²))/(sqrt(2π)σ)=1+2Σ_k>=1 exp(-2π²σ²k²)cos(2πkx). Analogy, not complex twisted theta theorem. Gaussian filtering σ_eff=sqrt(σ²+τ²), mean exact. Centered x∈[-.5,.5], direct indices−N..N remainder ≤2exp(-(N+.5)^2/(2σ²))/(sqrt(2π)σ(1-exp(-(N+1)/σ²))); Fourier1..K remainder ≤2exp(-2π²σ²(K+1)^2)/(1-exp(-2π²σ²(2K+3))). Calculated absolute tol1e-4, σ=.025/.05/.1/.2/.35/.5/.7/1/2 → direct1/1/1/3/5/5/7/9/17 terms vs Fourier29/14/7/3/2/1/1/0/0 plus DC. σ=.1 direct bound2.97344e-5, σ=.5 K1 and σ=1 DC bound5.35058e-9. Ordinary Poisson/dual theta established; hardware mip/EWA or lookup better baseline arbitrary assets. No runtime, visuals or asset claim. HOLD authored motifs only.
