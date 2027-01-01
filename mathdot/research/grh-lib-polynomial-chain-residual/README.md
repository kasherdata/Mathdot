# GRH Lib polynomial-chain residual transfer
8 distinct original Lib modules, 3,096 selected source lines; proposed 142/495 dedicated canonical path IDs, exact original pin 72fead102f663d5c7a407964a13dc0cf9d977207. Public source extraction only.
A restricted invariant-vector polynomial-chain argument suggests the ordinary fixed linear passive diffusion reduced-model residual certificate: for A contractive in the chosen norm, with α=||A||<1 and per-step residual ≤ε, initially exact, error after T ≤ ε(1−α^T)/(1−α). Calculated α=.98, ε=1e−5, T=120 gives .000455731; α=1 gives .0012. Ordinary orthonormal Krylov basis V and H=V*AV imply residual (VH−AV)q_j, with small Gram certificate. Conserved modes can force α=1; spectral radius not enough for nonnormal operator. Requires fixed A, initial state, forcing, physical norm, actual cost bottleneck. No finite-field result directly applies to real diffusion; conventional Krylov/modal/multigrid stronger. HOLD, calculated only. No code or GPU.
Receipts under grh/src/Lib/:
```
LocalGL/Iwahori/SortedExponents.lean|767136922606100f350a3d8d85e6cb48917c0e5d|1–520,318–420,468–514
LocalGL/Iwahori/SphericalExponents.lean|a412b735366f50bb2fd858dc74ffaf6d4453bf5a|1–520,70–179,266–342,343–462
LocalGL/Iwahori/QuadraticRelation.lean|f7624dae612e561b3d27ceb5d05cee80003f7f8c|1–476,202–292,301–381
LocalGL/Iwahori/HeckeDegrees.lean|4bfc4da3628c746b24e28d1f452358305cb303ad|1–520,265–335,363–428
LocalGL/Iwahori/ParahoricStructure.lean|08cddd361feb0d96e99ffcaa1a074f86189b6b9e|1–180,75–112,113–150,164–180
LocalGL/SphericalChainLemma.lean|da8cebc490830ff81a88793f9db388de5596e5df|1–520,206–256,257–321,323–349,352–435
LocalGL/Green/TauFunctions.lean|98f831aa6b2892b2ac2a5f0358a2c121a2c040bc|1–180,76–125,133–179
LocalGL/Green/HallAlgebra.lean|2dc7ef511692b0144e6b2e0da0bab888ec492397|1–180,64–121,126–180
```
