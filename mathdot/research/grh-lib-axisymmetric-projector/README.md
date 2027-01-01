# GRH r49 — authored axisymmetric projector (REJECT)
Pin lsernau/grh-lean72fead102f663d5c7a407964a13dc0cf9d977207. 8 distinct selected modules1921 lines,406/495, not proof verification. AllRanks coprime factors motivate ordinary P=(A−I)/g for known A=I+guuᵀ, take largest column. Perturb d(vvᵀ−wwᵀ), d/g0,.001,.05,.5,.99, g .1/.001/.00001,512 random orthonormal frames each7680 cases, coefficients and P F32 separately rounded. Strong ordinary reference Jacobi24 steps from rounded A and shifted power8. g.1,d/g.05: projector RMS2.33468°, power .00001373°, Jacobi .000013725; .99 projector37°, Jacobi .000926°, power34.97°. Exact axisymmetric g1e−5 projector RMS.16123°, Jacobi.13120°. ||P²−P||F max .0708 at split5%, .7906 at50%; guard insufficient to prove authored axis. Standard eigensystem or stored original direction stronger; explicit known multiplicity diagnostic only. No native/GPU/visual claims.
Exact paths relative grh/src/Lib:
GaloisRep/Main/AllRanks.lean 7a86821ecce4c2b47106005fc048f0b7dc3278c1 L170–230
GaloisRep/Main/AttachedRepresentations.lean 798011571b921c070a4c28aa627c14fbddcfd56c L173–230
GaloisRep/Main/CuspidalTypes.lean dca67a268f91650543c98e0225fe6cdfc23dc935 L68–109,171–219
GaloisRep/Main/Defs.lean 0b9ee440c7abdc4d935bfdea373ae5ed41874abc L66–137,149–161
GaloisRep/Main/DivisibleSelmerModules.lean 4d0860e29dd1881dec2622919cbb768d53febb33 L51–93,118–163
GaloisRep/Main/LocalConditions.lean 135c09a73b8e8f7205d3e18c129cac99b25d4d3f L85–143,229–247
GaloisRep/Main/OddRank.lean 76095588c14d67f41f0e3c2cab1d1c53b7c0a544 L121–145,199–241
GaloisRep/Main/QuadraticStep.lean 0408c828becf7d68459dc53e6b490f1d57e0ef8b L184–215,241–250
